import sqlite3
from config import DATABASE
from discord import ui, ButtonStyle, TextStyle
import discord
from typing import Any

skills = [ (_,) for _ in (['Python', 'SQL', 'API', 'Discord'])]
statuses = [ (_,) for _ in (['Prototip Oluşturma', 'Geliştirme Aşamasında', 'Tamamlandı', 'Güncellendi', 'Bırakılmış/Desteklenmiyor'])]

class DB_Manager:
    def __init__(self, database):
        self.database = database

    def create_tables(self):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute('''CREATE TABLE projects (
                            project_id INTEGER PRIMARY KEY,
                            user_id INTEGER,
                            project_name TEXT NOT NULL,
                            description TEXT,
                            url TEXT,
                            status_id INTEGER,
                            FOREIGN KEY(status_id) REFERENCES status(status_id)
                        )''') 
            conn.execute('''CREATE TABLE skills (
                            skill_id INTEGER PRIMARY KEY,
                            skill_name TEXT
                        )''')
            conn.execute('''CREATE TABLE project_skills (
                            project_id INTEGER,
                            skill_id INTEGER,
                            FOREIGN KEY(project_id) REFERENCES projects(project_id),
                            FOREIGN KEY(skill_id) REFERENCES skills(skill_id)
                        )''')
            conn.execute('''CREATE TABLE status (
                            status_id INTEGER PRIMARY KEY,
                            status_name TEXT
                        )''')
            conn.commit()
        print("Veri tabanı başarıyla oluşturuldu.")

    def __executemany(self, sql, data):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.executemany(sql, data)
            conn.commit()

    def __execute(self, sql, *data):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute(sql, *data)
            conn.commit()

    def __select_data(self, sql, data = tuple()):
        conn = sqlite3.connect(self.database)
        with conn:
            cur = conn.cursor()
            cur.execute(sql, data)
            return cur.fetchall()
            

    def default_insert(self):
        sql = 'INSERT OR IGNORE INTO skills (skill_name) values(?)'
        data = skills
        self.__executemany(sql, data)
        sql = 'INSERT OR IGNORE INTO status (status_name) values(?)'
        data = statuses
        self.__executemany(sql, data)

    def update_desc_project(self, project_name, user_id, desc: str):
        project_id = self.get_project_id(project_name, user_id)

        sql = "UPDATE projects SET description = ? WHERE project_id = ?"
        self.__execute(sql, desc, project_id)


    def insert_project(self, data):
        sql = 'INSERT OR IGNORE INTO projects (user_id, project_name, url, status_id) values(?, ?, ?, ?)'
        self.__executemany(sql, data)

    def insert_skill(self, user_id, project_name, skill):
        sql = 'SELECT project_id FROM projects WHERE project_name = ? AND user_id = ?'
        project_id = self.__select_data(sql, (project_name, user_id))[0][0]
        skill_id = self.__select_data('SELECT skill_id FROM skills WHERE skill_name = ?', (skill,))[0][0]
        data = [(project_id,skill_id)]
        sql = 'INSERT OR IGNORE INTO project_skills VALUES (?, ?)'
        self.__executemany(sql, data)

  
    def get_statuses(self):
        sql='SELECT status_name from status'
        return self.__select_data(sql)
        
    def get_status_id(self, status_name):
        sql = 'SELECT status_id FROM status WHERE status_name = ?'
        res = self.__select_data(sql, (status_name,))
        if res: return res[0][0]
        else: return None

    def get_projects(self, user_id):
        return self.__select_data(sql='SELECT * FROM projects WHERE user_id = ?', data = (user_id,))

    def get_project_id(self, project_name, user_id):
        return self.__select_data(sql='SELECT project_id FROM projects WHERE project_name = ? AND user_id = ?  ', data = (project_name, user_id,))[0][0]

    def get_skills(self):
        return self.__select_data(sql='SELECT * FROM skills')
    
    def get_project_skills(self, project_name):
        res = self.__select_data(sql='''SELECT skill_name FROM projects 
JOIN project_skills ON projects.project_id = project_skills.project_id 
JOIN skills ON skills.skill_id = project_skills.skill_id 
WHERE project_name = ?''', data = (project_name,) )
        return ', '.join([x[0] for x in res])
    
    def get_project_info(self, user_id, project_name):
        sql = """
SELECT project_name, description, url, status_name FROM projects 
JOIN status ON
status.status_id = projects.status_id
WHERE project_name=? AND user_id=?
"""
        return self.__select_data(sql=sql, data = (project_name, user_id))

    def get_project_desc(self, user_id):
        sql = "SELECT description FROM projects WHERE user_id = ?"
        return self.__select_data(sql, user_id)
    

    def update_projects(self, param, data):
        self.__executemany(f"UPDATE projects SET {param} = ? WHERE project_name = ? AND user_id = ?", [data]) # data ('atr', 'mew', 'name', 'user_id')


    def delete_project(self, user_id, project_id):
        sql = "DELETE FROM projects WHERE user_id = ? AND project_id = ? "
        self.__executemany(sql, [(user_id, project_id)])

    def delete_skill(self, project_id, skill_id):
        sql = "DELETE FROM skills WHERE skill_id = ? AND project_id = ? "
        self.__executemany(sql, [(skill_id, project_id)])

class ProjectAddModal(ui.Modal, title="Proje Ekle"):
    field_name = ui.TextInput(label="Proje Adı")
    field_link = ui.TextInput(label="Proje Linki", style=TextStyle.paragraph)
    field_status = ui.TextInput(label="Proje Durumu", style=TextStyle.paragraph)

    def __init__(self, portal, view: ui.View):
        super().__init__()
        self.portal = portal
        self.parent_view = view

    # Modal pencere istendiğinde çağrılan bir yöntem
    async def on_submit(self, interaction: discord.Interaction):
        # Girilen verilerle mesajı güncelleme
        await interaction.message.edit(content=f'*** Eklenen Proje ***\n'
                                               f'Proje İsmi: {self.field_name}\n'
                                               f'Proje Linki: {self.field_link}\n'
                                               f'Proje Durumu: {self.field_status}\n'
                                               'Ayrıca açıklama eklemek isterseniz !add_desc_project komudunu kullanabilirsiniz!')
        # Yanıtın daha önce gönderilip gönderilmediğini kontrol etme
        self.portal.register_value("name", self.field_name.value)
        self.portal.register_value("link", self.field_link.value)
        self.portal.register_value("status", self.field_status.value)
        self.parent_view.stop()

class ProjectAddButton(ui.Button):
    # Belirli özellikler sahip bir butonun başlatılması
    def __init__(self, portal, label="Proje Ekle", style=ButtonStyle.blurple, row=0):
        super().__init__(label=label, style=style, row=row)
        self.portal = portal

    # Butona basıldığında çağrılan bir yöntem
    async def callback(self, interaction: discord.Interaction):
        # Kullanıcıya doğrudan mesaj gönderme
        await interaction.user.send("Proje ekleme formuna girdiniz!")
        # Butona basılan kanala bir mesaj gönderme
        await interaction.message.channel.send("Proje ekleme formuna girdiniz!")
        # Modal pencereyi açma
        await interaction.response.send_modal(ProjectAddModal(self.portal, self.view))
        # Basıldıktan sonra butonun stilini değiştirme
        self.style = ButtonStyle.gray

        # Yanıtın daha önce gönderilip gönderilmediğini kontrol etme
        if not interaction.response.is_done():
            # Gecikmeli yanıt için hazırlık yapma
            await interaction.response.defer()

class ProjectAddView(ui.View):
    # Görünümü başlatma
    def __init__(self):
        super().__init__()
        self.portal = DataPortal()
        # Görünüme bir buton ekleme
        self.add_item(ProjectAddButton(label="Proje Ekle!", portal=self.portal))

class DataPortal:
    def __init__(self):
        self.datas: dict[str, Any] = {}

    def register_value(self, name: str, value: Any):
        if name not in self.datas.keys():
            self.datas[name] = value

    def change_value(self, name: str, value: Any):
        if name in self.datas.keys():
            self.datas[name] = value

    def get_value(self, name: str) -> Any | None:
        if name in self.datas.keys():
            return self.datas[name]

        return None

if __name__ == '__main__':
    manager = DB_Manager(DATABASE)
    manager.create_tables()
    manager.default_insert()
