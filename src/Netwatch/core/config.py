import yaml
import os.path as path


class Config:
    def __init__(self):

        if path.exists("config.yaml"):
            with open("config.yaml", "r") as file:
                config = yaml.safe_load(file)

                self.logging_level = config["logging"]["level"]
                self.logging_file = config["logging"]["file"]
                self.network_host = config["network"]["hosts"]
                self.interval = config["network"].get("interval", 30)
                self.state_file = config["network"].get("state_file", "logs/state.json")

        else:
            print("No se encontró el archivo de configuración 'config.yaml'. Por favor, asegúrese de que el archivo exista en el directorio actual.")
            
        
           


