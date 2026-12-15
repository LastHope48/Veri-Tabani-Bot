import sqlite3
import string
from typing import Final, Any, overload

class DBManager:
    '''
    Veri tabanı yönetimi.
    '''

    COMMAND_TEMPLATES: Final[dict[str, string.Template]] = {
        "create_table": string.Template("CREATE TABLE $ifcheck $name$args"),
        "insert": string.Template(
            """
            INSERT INTO $name VALUES
            """
        ),
        "delete_input": string.Template(
            """
            DELETE FROM $name WHERE $find = ?
            """
        )

    }

    def __init__(self, filename: str = "database.db"):
        self.filename = filename

        self.con = sqlite3.connect(self.filename)
        self.cur = self.con.cursor()

    def mktable(self, table_name: str, *args, create_if_not = True):
        '''
        Veri tabanına table oluşturmanızı sağlar.
        '''

        self.cur.execute(
            DBManager.COMMAND_TEMPLATES["create_table"].substitute(
                ifcheck="IF NOT EXISTS" if create_if_not else "",
                args=args,
                name=table_name
            )
        )

    def insertvalue(self, table_name: str, values: list[tuple[Any, ...]]):
        '''
        Veri tabanına insert yapmanızı sağlar.
        '''

        command = DBManager.COMMAND_TEMPLATES["insert"].substitute(name=table_name)

        for i in range(len(values)):

            args_text = "("
            for u in range(len(values[i])):

                if type(values[i][u]) != str:
                    args_text += str(values[i][u])
                else:
                    args_text += f"'{values[i][u]}'"

                args_text += ","

            args_text += "),"
            args_text = args_text[:-3]
            args_text += ")"


            command += args_text

        command = command.strip()
        command = command.lstrip('"')
        print(command)
        print(repr(command))


        self.cur.execute(
            command
        )

    def delinput(self, table_name: str, find_value: str, value):
        command = DBManager.COMMAND_TEMPLATES["delete_input"].substitute(table_name, find_value)

        self.cur.execute(command, value if type(value) == tuple else (value,))
        

    def commit(self):
        self.con.commit()

    @overload
    def close(self): ...

    @overload
    def close(self, commit: bool = True): ...

    def close(self, commit=True):
        if commit: self.commit()

        self.cur.close()
        self.con.close()
