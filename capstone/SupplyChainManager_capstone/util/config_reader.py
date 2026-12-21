from configparser import ConfigParser
from pathlib import Path

class ConfigReader:
    def __init__(self, path='config.ini'):
        self.path = Path(path)
        self.config = ConfigParser()
        if not self.path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.path}. Copy config.example.ini to config.ini.")
        self.config.read(self.path)
    def get(self, section, key, fallback=None):
        return self.config.get(section, key, fallback=fallback)
    def sql_connection_string(self):
        driver=self.get('sqlserver','driver','ODBC Driver 18 for SQL Server')
        server=self.get('sqlserver','server','localhost')
        database=self.get('sqlserver','database','SupplyChainDB')
        username=self.get('sqlserver','username','')
        password=self.get('sqlserver','password','')
        trusted=self.get('sqlserver','trusted_connection','yes').lower() in ('yes','true','1')
        encrypt=self.get('sqlserver','encrypt','yes')
        trust_cert=self.get('sqlserver','trust_server_certificate','yes')
        parts=[f'DRIVER={{{driver}}}',f'SERVER={server}',f'DATABASE={database}',f'Encrypt={encrypt}',f'TrustServerCertificate={trust_cert}']
        parts.append('Trusted_Connection=yes' if trusted else f'UID={username};PWD={password}')
        return ';'.join(parts)+';'
