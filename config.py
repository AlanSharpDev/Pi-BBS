import os
import json

CONFIG_FILE = "bbs_config.json"

DEFAULT_CONFIG = {
    "telnet_port": 23,
    "telnet_host": "0.0.0.0",
    "ftp_port": 21,
    "ftp_host": "0.0.0.0",
    "ftp_directory": "ftp_files",
    "database_file": "bbs.db",
    "max_connections": 10,
    "connection_timeout": 600,
    "admin_username": "admin",
    "admin_password": "admin",
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return DEFAULT_CONFIG

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

config = load_config()
