from flask import Flask, render_template, request, redirect, url_for, Response
from logic import Operations
import os
import io

app = Flask(__name__)


manager = Operations([])
@app.route('/', methods=['GET', 'POST'])
def index():
    origin = request.form.get('origin', '').strip().title()
    dest = request.form.get('dest', '').strip().title()
    btn_action = request.form.get('btn_action')
    
    is_loaded = request.args.get('loaded') == 'true' or request.method == 'POST'
    
    d_results, t_results, recommended = [], [], None
    show_manage, is_edit, edit_city, error = False, False, None, None

    if request.method == 'POST' and origin and dest:
        towns_exist = origin in manager.graph and dest in manager.graph
        
        if origin == dest:
            error = "Origin and destination are the same."
            
        elif btn_action == 'calculate':
            if not towns_exist:
                error = f"One or both towns ({origin}, {dest}) do not exist in the map."
            else:
                d_results = manager.runRanking("distance", origin, dest)
                t_results = manager.runRanking("time", origin, dest)
                recommended = manager.get_recommendation(d_results, t_results)
                if not recommended:
                    error = "No route found."
                    
        elif btn_action == 'edit_add':
            show_manage = True
            edit_city = manager.get_city_details(origin, dest)
            is_edit = True if edit_city else False
            if not edit_city:
                edit_city = {"name": origin, "target": dest, "dist": "", "time": ""}

    return render_template('index.html', 
                        origin=origin, dest=dest, 
                        d_results=d_results, t_results=t_results, 
                        recommended=recommended, show_manage=show_manage,
                        is_edit=is_edit, edit_city=edit_city, error=error,
                        stats=manager.get_stats(),
                        loaded=is_loaded)

@app.route('/manage_town', methods=['POST'])
def manage_town():
    action = request.form.get('action')
    name = request.form.get('name')
    target = request.form.get('target')
    dist = request.form.get('dist')
    time = request.form.get('time')
    origin = request.form.get('origin', '')
    dest = request.form.get('dest', '')

    if action == 'delete':
        manager.delete_connection(name, target)
        msg = f"Deleted edge: {name},{target}"
    else:
        manager.update_connection(name, target, dist, time)
        msg = f"Saved edge: {name},{target}"

    return render_template('index.html', 
                            message=msg, 
                            origin=origin, 
                            dest=dest, 
                            show_manage=False, 
                            is_edit=False, 
                            edit_city=None,
                            stats=manager.get_stats(),
                            loaded=True)

@app.route('/upload_network', methods=['POST'])
def upload_network():
    file = request.files.get('file')
    if file:
        manager.graph.clear()
        manager.road_set.clear()
        manager.load_data(file)
        return redirect(url_for('index', loaded='true'))
    return redirect(url_for('index'))

@app.route('/download_network')
def download_network():
    output = io.StringIO()
    for src, connections in manager.graph.items():
        for dest, dist, time in connections:
            output.write(f"{src},{dest},{dist},{time}\n")
    
    content = output.getvalue()
    output.close()
    
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-disposition": "attachment; filename=network_map.txt"}
    )

@app.route('/view_graph')
def view_graph():
    folder = 'static/graphs'
    if not os.path.exists(folder):
        os.makedirs(folder)
        
    path = os.path.join(folder, 'network_map.png')
    manager.generate_graph(path)
    return render_template('graph.html')

@app.route('/load_default')
def load_default():
    if os.path.exists('default_map.txt'):
        manager.graph.clear()
        manager.road_set.clear()
        with open('default_map.txt', 'rb') as f:
            manager.load_data(f)
    return redirect(url_for('index', loaded='true'))

if __name__ == '__main__':
    app.run(debug=True)