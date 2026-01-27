import global_vars

def define(key):
    if key == "":
        global_vars.VARS["api_key"] = "gU0Q5mKpX7xZzrfb"
    else:
        global_vars.VARS["custom_api_key"] = key