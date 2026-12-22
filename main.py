from flask import (
    Flask, 
    request, 
    render_template, 
    send_file, 
    redirect, 
    url_for, 
    abort,
    jsonify,
    Response
)
from datetime import datetime

from zipfile import (
    ZipFile, 
    is_zipfile
)
from core import (
    CONFIG_JSON,
    create_config_json,
    read_config_json,
    write_data_to_config_json
)

import os
import sys
import time
import ast
import argparse 

parser = argparse.ArgumentParser(
    description='Local HTTP server, file upload server'
)

###

parser.add_argument(
    '-v',
    '--version',
    action='store_true',
    help='show version program'
)

parser.add_argument(
    '--host',
    type=str,
    help="Set other host for run program"
)

parser.add_argument(
    '--port',
    type=str,
    help="Set other port for run program"
)

###

app = Flask(__name__)

VERSION = "0.2.7"

# Settings
HOST="0.0.0.0"
PORT="5000"

###

args = parser.parse_args()

if args.version:
    print(f'Version My HTTP Server: {VERSION}')
    sys.exit(0)

if args.host:
    HOST = args.host if args.host else '0.0.0.0'

if args.port:
    PORT = args.port if args.port else '5000'
###

abspath = os.path.abspath(".")

# Dirs
if getattr(sys, 'frozen', False):
    UPLOADS_DIR = os.path.join(abspath, "uploads")
    ZIP_ARCHIVE_DIR = os.path.join(abspath, "zip_archive")
else:
    UPLOADS_DIR = "uploads"
    ZIP_ARCHIVE_DIR = "zip_archive"

# Logs
Logs = []

# Files
ZIP_FILENAME = "files.zip"


# FULL PATH 
if getattr(sys, 'frozen', False):
    FULL_PATH_ZIPFILE = os.path.join(abspath, ZIP_ARCHIVE_DIR, ZIP_FILENAME)
else:
    FULL_PATH_ZIPFILE = os.path.join(ZIP_ARCHIVE_DIR, ZIP_FILENAME)

# if create zip, return file to download
start_create_zip = False

# Make dirs if not exists
os.makedirs(ZIP_ARCHIVE_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

width = 50

DATA_CONFIG = read_config_json()

def get_time_for_logs():
    return datetime.now().strftime("%H:%M:%S")

def get_remote_addr():
    if request.remote_addr == "127.0.0.1":
        return True
    else:
        return False

def data_comparison_in_config_file(NEW_DATA):
    msg_success = "[ WRITE NEW DATA ]"
    msg_fail = "[ NOT WRITE DATA, THAT`S NOT NEW DATA]"

    if NEW_DATA != read_config_json():
        write_data_to_config_json(NEW_DATA)
        return True, msg_success
    else:
        return False, msg_fail
    
@app.route("/")
def index():
    global files_dir
    files_dir = os.listdir(UPLOADS_DIR)

    if get_remote_addr():
        return render_template("index.html", files_dir=files_dir, logs=Logs, guests=False, version=f"version: {VERSION}", zipfile=ZIP_FILENAME, dict=DATA_CONFIG["Security"])
    else:
        return render_template("index.html", files_dir=files_dir, logs=Logs, guests=True, version=f"version: {VERSION}", zipfile=ZIP_FILENAME, dict=DATA_CONFIG["Security"])



@app.route("/upload", methods=["POST", "GET"])
def upload_file():
    if request.method == "POST":
        file = request.files.get("file")            

        allowed = tuple(DATA_CONFIG["Allowed Types"])
        prohibited = tuple(DATA_CONFIG["Prohibited types"])
        filename = file.filename.lower()
        if filename.endswith(prohibited):
            print(f"[x] Its file types {filename} in prohibited types...")
        elif allowed and not filename.endswith(allowed):
            print(f"[x] Its file types {filename} not in allowed")
        else:
            path = os.path.join(UPLOADS_DIR, file.filename)
            file.save(path)

            msg = f"Файл '{file.filename}' добавлен на сервер"
            Logs.append(f"{len(Logs)} : {msg:<{width}}: {get_time_for_logs()}")
                
    return redirect(url_for("index"))


@app.route("/get_file/<string:file>")
def get_file(file):
    path = os.path.join(UPLOADS_DIR, file)
    if os.path.exists(path):
        return send_file(path, as_attachment=False)


@app.route("/delete/<string:filename>")
def delete_file(filename):
    path = os.path.join(UPLOADS_DIR, filename)

    security_list = DATA_CONFIG["Security"]

    if filename in security_list:
        print("[ NOT REMOVE FILE FROM SECURITY LIST IN CONFIG, THAT`S NOT DELETE FILE]")

        msg = f"Файл '{filename}' нельзя удалить"
        Logs.append(f"{len(Logs)} : {msg:<{width}}: {get_time_for_logs()}")

        return redirect(url_for("index"))
        
    else:
        if os.path.exists(path):
            os.remove(path)
            msg = f"Файл '{filename}' удалён с сервера "
            Logs.append(f"{len(Logs)} : {msg:<{width}}: {get_time_for_logs()}")

        print("[ DELETE THIS FILE, THAT'S NOT EXISTS IN SECURITY LIST ]")

    return redirect(url_for("index"))


@app.route("/create-zip-archive", methods=["POST"])
def create_zip_archive():
    global start_create_zip

    if request.method == "POST":    
        result = request.get_json()

        start_create_zip = True
        print(f"[ START CREATE ZIP ] : {start_create_zip}")
        
        with ZipFile(FULL_PATH_ZIPFILE, "w") as myzip:
            print(result)
            for i in result:
                src_path = os.path.join(UPLOADS_DIR, i)
                if os.path.exists(src_path):
                    myzip.write(src_path, arcname=i.split(os.sep)[-1])
                else:
                    print(f"File not founded : {src_path}")

        print(f"[ CREATE ZIP FILE ] : {FULL_PATH_ZIPFILE}")

        return send_file(FULL_PATH_ZIPFILE, as_attachment=True, download_name=ZIP_FILENAME)
    else:
        return render_template("page_not_found.html")


@app.route("/get-zip-archive", methods=['GET', 'POST'])
def get_zip_archive():
    global start_create_zip

    
    print(f"NOW : {start_create_zip}")
    if start_create_zip:
        while not is_zipfile(FULL_PATH_ZIPFILE):
            print(f"The zip file {FULL_PATH_ZIPFILE} has not been created yet")
            time.sleep(2)
            
        start_create_zip = False
        print(f"[ CREATE ZIP_FILE ] : {FULL_PATH_ZIPFILE}")
        
        def generate():
            try:
                with open(FULL_PATH_ZIPFILE, 'rb') as file:
                    while True:
                        chunk = file.read(4096)
                        if not chunk:
                            break
                        yield chunk
            finally:
                if os.path.exists(FULL_PATH_ZIPFILE):
                    os.remove(FULL_PATH_ZIPFILE)

        start_create_zip = False

        return Response(generate(), mimetype='application/octet-stream',  headers={'Content-Disposition': f'attachment; filename="{ZIP_FILENAME}"'})
    else:
        return redirect(url_for("index"))

@app.route("/security-file", methods=["POST"])
def security_file():
    if request.method == "POST":
        if get_remote_addr():
            result = request.get_json()
            if create_config_json():
                for item in result:
                    if item in DATA_CONFIG["Security"]:
                        print(f"[ ITEM EXISTS IN LIST, THAT`S NOT APPEND IN LIST ] : {item}")
                    else:
                        msg = f"Для файла '{item}' включена защита от удаления "
                        Logs.append(f"{len(Logs)} : {msg:<{width}}: {get_time_for_logs()}")
                        print(f"[ ITEM APPEND IN LIST ] : {item}")
                        DATA_CONFIG["Security"].append(item)

                result, msg = data_comparison_in_config_file(DATA_CONFIG)
                if result:
                    print(msg)
                else:
                    print(msg)

    return redirect(url_for("index"))

@app.route("/delete-security-file", methods=["POST"])
def delete_security_file():
    if request.method == "POST":
        if get_remote_addr():
            result = request.get_json()
            if create_config_json():
                security_file = DATA_CONFIG["Security"]
                for item in result:
                    if item in security_file:
                        msg = f"Для файла '{item}' отключена защита от удаления "
                        Logs.append(f"{len(Logs)} : {msg:<{width}}: {get_time_for_logs()}")
                        security_file.remove(item)
                        print(f"[ REMOVE ITEM IN SECURITY FILE LIST : {item} ]")
                            
                result, msg = data_comparison_in_config_file(DATA_CONFIG)
                if result:
                    print(msg)
                else:
                    print(msg)

        return redirect(url_for("index"))

@app.route("/config")
def edit_config():
    if get_remote_addr():
        return render_template("edit_config.html", data=DATA_CONFIG)
    else:
        abort(404)

@app.route("/save-config", methods=["POST"])
def save_config():
    global DATA_CONFIG
    if request.method == "POST":
        raw_data = request.form.get("data_config")
        not_formatted_new_data = ast.literal_eval(raw_data)

        formatted_new_data_allowed_type = [item.lower() for item in not_formatted_new_data["Allowed Types"]]
        not_formatted_new_data["Allowed Types"] = formatted_new_data_allowed_type

        format_new_data = not_formatted_new_data
        DATA_CONFIG = format_new_data
        write_data_to_config_json(DATA_CONFIG)
        return redirect(url_for("index"))

@app.route("/search-file", methods=["POST"])
def search_file():
    if request.method == "POST":
        response = request.get_json()
        result_list_find_files = []
        for item in files_dir:
            if response in item:
                result_list_find_files.append(item)

        return jsonify(
            {
                'status': 'success',
                'find_files': result_list_find_files
            }
        )



@app.errorhandler(404)
def error_page(error):
    return render_template("page_not_found.html")

if __name__ == "__main__":
    app.run(debug=True, host=HOST, port=PORT)