"""Demo API surface with deliberately insecure endpoints for auditing."""
import subprocess
import yaml
import requests


def run_command(user_input):
    return subprocess.check_output(user_input, shell=True)


def load_config(path):
    with open(path) as fh:
        return yaml.load(fh.read())


def fetch(url):
    return requests.get(url, verify=False).text


def evaluate_expression(expr):
    return eval(expr)


def start_server():
    from flask import Flask
    app = Flask(__name__)
    app.run(host="0.0.0.0", port=5000, debug=True)
