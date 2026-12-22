import os
import json

# Config File
CONFIG_JSON = "config.json"

def create_config_json():
    if not os.path.exists(CONFIG_JSON):
        with open(CONFIG_JSON, "w", encoding="utf-8") as file:
            dict_config = {
                "Security": [],
                "Allowed Types": [],
                "Prohibited types": []
            }
            json.dump(dict_config, file, indent=4)
            print(f"[ FILE CONFIG CREATE ] : {file.name}")

            return True    
        
    else:
        print(f"[ FILE CONFIG EXISTS ] : {CONFIG_JSON}")
        return True

def read_config_json():
    dict_config_json = None
    try:
        def read_file():
            with open(CONFIG_JSON, "r", encoding="utf-8") as file:
                dict_config_json = json.load(file)
                return dict_config_json

        return read_file()
    except FileNotFoundError:
        print(f"[-] File config.json not exists... create file")
        create_config_json()
    finally:
        dict_config_json = read_file()
    return dict_config_json
        

def write_data_to_config_json(dict_config):
    try:
        with open(CONFIG_JSON, "w", encoding="utf-8") as file:
            json.dump(dict_config, file, ensure_ascii=False, indent=4)
            return True
    except FileNotFoundError as error:
        print(error)
        return False