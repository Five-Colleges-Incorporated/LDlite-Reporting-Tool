import os
from .handlers import Handlers
from .adapters.output_file import LocalOutputFile
from .adapters.script_files import ScriptFiles
from .adapters.postgres import PostgresDB

def launch():
    os.makedirs(os.getenv('query_filepath'), exist_ok=True)
    os.makedirs(os.getenv('output_filepath'), exist_ok=True)

    outfile = LocalOutputFile(os.getenv("output_filepath"))
    script_files = ScriptFiles(os.getenv("query_filepath"))
    db = PostgresDB(dbname=os.getenv("dbname"), user=os.getenv("user"),
                    password=os.getenv("password"), host=os.getenv("host"), port=os.getenv("port"))
    handlers = Handlers(output_file_creator=outfile, script_files=script_files, db=db)

    from .desktop import ActionMenu
    ActionMenu(handlers)
