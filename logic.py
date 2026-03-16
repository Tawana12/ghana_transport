import heapq
from collections import defaultdict
import networkx as nx
import matplotlib.pyplot as plt

class Operations:
    def __init__(self, connections):

        self.connections = connections
        self.graph = defaultdict(list)

        self.nodes = set()
        self.FuelPrice = 11.95
        self.TimePrice = 0.5

        self.road_set = set()

        # creating an undirected graph
        for src, dest, dist, time in connections:
            self.graph[src].append((dest, dist, time))
            self.graph[dest].append((src, dist, time))
            self.nodes.update([src, dest])
            self.road_set.add(tuple(sorted((src, dest))))

        #path finder returns a route which is from end to start
        #the result will be a list of dictionaries
        #were each dictionary is designed as follows (key = Node Before, its value is the Node Coming After it
        # as result the route will be in its reverse
        # this stops once we get to the start, where if we try to use is a key, there is no value

    def load_data(self, file_storage):
        data = file_storage.read().decode("utf-8")
        lines = data.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            line = line.replace(',', ' ')
            parts = line.split()
            
            if len(parts) >= 4:
                u = parts[0].strip().title()
                v = parts[1].strip().title()
                try:
                    w = float(parts[2])
                    t = float(parts[3])
                    # Change this line to match your existing method name:
                    self.update_connection(u, v, w, t)
                except ValueError:
                    continue

    def reverse(self, dic, dest):
        path = []
        curr = dest
        while curr is not None:
            path.append(curr)
            curr = dic.get(curr)
        return path[::-1]

    def getPathWeight(self, path, weight_type):
        total = 0


        for i in range(len(path) - 1):
            for neighbor, distance, time in self.graph[path[i]]:
                if neighbor == path[i+1]:
                  if weight_type == "distance":
                    total += distance
                  else:
                    total += time
                  break
        return total

    def update_connection(self, src, dest, dist, time):
        src = src.strip().title()
        dest = dest.strip().title()
        dist = float(dist)
        time = float(time)

        if src in self.graph:
            self.graph[src] = [edge for edge in self.graph[src] if edge[0] != dest]

        if dest in self.graph:
            self.graph[dest] = [edge for edge in self.graph[dest] if edge[0] != src]

        self.graph[src].append((dest, dist, time))
        self.graph[dest].append((src, dist, time))
        self.road_set.add(tuple(sorted((src, dest))))

    def delete_connection(self, src, dest):
        src = src.strip().title()
        dest = dest.strip().title()

        if src in self.graph:
            self.graph[src] = [edge for edge in self.graph[src] if edge[0] != dest]

        if dest in self.graph:
            self.graph[dest] = [edge for edge in self.graph[dest] if edge[0] != src]

        if src in self.graph and len(self.graph[src]) == 0:
            self.graph.pop(src, None)

        if dest in self.graph and len(self.graph[dest]) == 0:
            self.graph.pop(dest, None)

    def get_stats(self):
        #returns the totl count of towns and road connections
        return {
            "towns": len(self.graph),
            "roads": len(self.road_set)
        }

    def pathFinder(self, weight_type, src, dest, blockedNodes=set(), blockedPaths=set(), threshold=float('inf')):
        
        main_scores = {src: 0}
        other_scores = {src: 0}

        # the pq starts with (current_weight, city)
        pq = [(0, src)]
        visited = set()
        pred = {}

        while pq:
            curr_main_w, curr = heapq.heappop(pq)

            # skip path if it already exceeds the allowed weight
            if curr_main_w > threshold:
                continue

            if curr in visited:
                continue
            visited.add(curr)

            if curr == dest:
                break


            for city, distance, time in self.graph.get(curr, []):
                # avoiding blocked paths or nodes
                if city in blockedNodes or (curr, city) in blockedPaths or (city, curr) in blockedPaths:
                    continue

                #choosing the main variable
                if weight_type=="distance":
                  mainVar = distance
                  otherVar = time
                else:
                  mainVar = time
                  otherVar = distance

                new_main_w = curr_main_w + mainVar


                if new_main_w < main_scores.get(city, float('inf')):
                    main_scores[city] = new_main_w
                    other_scores[city] = other_scores[curr] + otherVar
                    pred[city] = curr
                    heapq.heappush(pq, (new_main_w, city))

       
        finalPath = self.reverse(pred, dest)

        
        if not finalPath or finalPath[-1] != dest:
            return None, float('inf'), 0

        #returns final Path, and both the total time and total distance
        return finalPath, main_scores[dest], other_scores[dest]

    def fuelCost(self, distance):
        return (distance / 8) * self.FuelPrice

    def totalCost(self, distance, time):
        return self.fuelCost(distance) + (self.TimePrice * time)

    def get_city_details(self, city_a, city_b):
        city_a = city_a.strip().title()
        city_b = city_b.strip().title()

        if city_a in self.graph:
            for neighbor, d, t in self.graph[city_a]:
                if neighbor == city_b:
                    return {"name": city_a, "target": city_b, "dist": d, "time": t}
        return None

    def get_recommendation(self, d_results, t_results):
        all_paths = d_results + t_results
        if not all_paths:
            return None

        recommended = all_paths[0]
        for path in all_paths:
            if path['cost'] < recommended['cost']:
                recommended = path
        return recommended

    def runRanking(self, weight_type, origin, destination, N=3):
        ### we first find the best route
        # then we were have to find the next two by runnning pathfinder through the nodes and neighbouring again
        # using the yen's algorithm approach, we will be trying alternative nodes we have not tried in our prev runs
        # hence we will have  root path, before we branch and new path which we will get after calculating
        # a potential (2nd best is obtained by by calculating sum of the weight used i.e distance or time)
        # we will log it into paths. if the length of paths is greater or equal to the 2 we are looking for
        # for all incoming paths, we only to compare if the weight of the nodes we encounter is within the weight allowed
        # to be more efficient, set threshold of weight allowed by subtracting path with the largest weight and the rootpath weight 
        # that way we dont have to go through unnecessarily long paths
        res = self.pathFinder(weight_type, origin, destination)

        if res[0] is None:
            return []

        paths = [res[0]]
        weights = [res[1]]
        others = [res[2]]

        alternatives = []
        seen_in_alternatives = set()

        for n in range(N - 1):
            last_path = paths[-1]

            for i in range(len(last_path) - 1):
                first_sub = last_path[:i+1]
                root_w = self.getPathWeight(first_sub, weight_type)

                if weight_type == "distance":
                    other_type = "time"
                else:
                    other_type = "distance"

                root_o = self.getPathWeight(first_sub, other_type)

                threshold = float('inf')
                if len(weights) >= N:
                    threshold = max(weights) - root_w

                blocked_nodes = set(first_sub[:-1])
                blocked_edges = {(p[i], p[i+1]) for p in paths if p[:i+1] == first_sub}

                new_p = self.pathFinder(weight_type, last_path[i], destination, blocked_nodes, blocked_edges, threshold)

                if new_p[0] is not None:
                    full_path = first_sub[:-1] + new_p[0]
                    total_w = root_w + new_p[1]
                    total_o = root_o + new_p[2]

                    path_tuple = tuple(full_path)

                    is_already_a_top_path = full_path in paths
                    is_already_in_waiting_room = path_tuple in seen_in_alternatives

                    if not is_already_a_top_path and not is_already_in_waiting_room:
                        heapq.heappush(alternatives, (total_w, full_path, total_o))
                        seen_in_alternatives.add(path_tuple)

            if not alternatives:
                break

            best_w, best_p, best_o = heapq.heappop(alternatives)

            paths.append(best_p)
            weights.append(best_w)
            others.append(best_o)

        final_results = []
        for i in range(len(paths)):
            p = paths[i]
            w = weights[i]
            o = others[i]

            if weight_type == "distance":
                d_val = w
                t_val = o
            else:
                d_val = o
                t_val = w

            entry = {
                "rank": i + 1,
                "path": " > ".join(p),
                "dist": d_val,
                "time": t_val,
                "cost": round(self.totalCost(d_val, t_val), 2)
            }
            final_results.append(entry)

        return final_results
    def generate_graph(self, filepath):
        graph = self.graph 
        G = nx.DiGraph()
        
        for src, values in graph.items():
            for dest, dist, time in values:
                G.add_edge(src, dest, weight=dist)

        plt.figure(figsize=(14, 10))
        pos = nx.spring_layout(G, k=0.8, iterations=50)
        
        nx.draw(
            G, 
            pos, 
            with_labels=True, 
            node_size=1000,          
            node_color="lightblue", 
            font_size=6,            
            font_weight="bold")
        
        plt.savefig(filepath)
        plt.close()