"""Print every SQLite foreign key probe as JSON. Author: Sandeep Belgavi."""
import json

import fk

if __name__ == '__main__':
    result = fk.run_all()
    result.pop('sqlite_version')
    print(json.dumps(result, indent=2))
