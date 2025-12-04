import sqlite3
from datetime import datetime

DATABASE = "tasks.db"

class Database:

    def __init__(self, db_path=DATABASE):
        self.db_path = db_path

    def connect(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            return conn, cursor
        except sqlite3.Error as e:
            print(f"Ошибка подключения к базе данных: {e}")
            return None, None

    def create_tables(self):

        try:
            conn, cursor = self.connect()
            if conn is None:
                return False

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    user_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                        ON DELETE SET NULL
                )
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_tasks_user_id 
                ON tasks(user_id)
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_tasks_priority 
                ON tasks(priority)
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_users_username 
                ON users(username)
            ''')

            conn.commit()
            conn.close()
            print("Таблицы успешно созданы")
            return True

        except sqlite3.Error as e:
            print(f"Ошибка при создании таблиц: {e}")
            return False

    def execute(self, query, params=()):
        try:
            conn, cursor = self.connect()
            if conn is None:
                return 0

            cursor.execute(query, params)
            rowcount = cursor.rowcount
            conn.commit()
            conn.close()
            return rowcount

        except sqlite3.Error as e:
            print(f"Ошибка при выполнении запроса: {e}")
            return 0

    def fetchall(self, query, params=()):

        try:
            conn, cursor = self.connect()
            if conn is None:
                return []

            cursor.execute(query, params)
            result = cursor.fetchall()
            conn.close()
            return result

        except sqlite3.Error as e:
            print(f"Ошибка при получении данных: {e}")
            return []

    def fetchone(self, query, params=()):

        try:
            conn, cursor = self.connect()
            if conn is None:
                return None

            cursor.execute(query, params)
            result = cursor.fetchone()
            conn.close()
            return result

        except sqlite3.Error as e:
            print(f"Ошибка при получении данных: {e}")
            return None


class Task:

    def __init__(self, id, title, priority, user_id=None, created_at=None):

        self.id = id
        self.title = title
        self.priority = priority
        self.user_id = user_id
        self.created_at = created_at

    def __str__(self):

        priority_emoji = {
            "Высокий": "🔴",
            "Средний": "🟡",
            "Низкий": "🟢"
        }.get(self.priority, "⚪")

        date_str = ""
        if self.created_at:
            date_str = f" ({self.created_at[:10]})"

        user_info = f" [user:{self.user_id}]" if self.user_id else ""

        return f"{self.id:3}. {self.title:30} [{priority_emoji} {self.priority}]{user_info}{date_str}"

    def to_dict(self):

        return {
            'id': self.id,
            'title': self.title,
            'priority': self.priority,
            'user_id': self.user_id,
            'created_at': self.created_at
        }


class User:

    def __init__(self, id, username, full_name, created_at=None):

        self.id = id
        self.username = username
        self.full_name = full_name
        self.created_at = created_at

    def __str__(self):

        date_str = f" (с {self.created_at[:10]})" if self.created_at else ""
        return f"👤 {self.id}: {self.username} ({self.full_name}){date_str}"

class TaskManager:

    def __init__(self, db):
        self.db = db

    def get_all_tasks(self):
        query = '''
            SELECT id, title, priority, user_id, created_at 
            FROM tasks 
            ORDER BY created_at DESC
        '''
        rows = self.db.fetchall(query)

        tasks = []
        for row in rows:
            task = Task(
                id=row[0],
                title=row[1],
                priority=row[2],
                user_id=row[3],
                created_at=row[4]
            )
            tasks.append(task)

        return tasks

    def add_task(self):
        print("\n➕ ДОБАВЛЕНИЕ НОВОЙ ЗАДАЧИ")

        title = input("Введите название задачи: ").strip()
        if not title:
            print("Название задачи не может быть пустым!")
            return

        valid_priorities = ["Низкий", "Средний", "Высокий"]
        while True:
            priority = input("Введите приоритет (Низкий/Средний/Высокий): ").strip()
            if priority in valid_priorities:
                break
            print(f"Пожалуйста, введите один из вариантов: {', '.join(valid_priorities)}")

        user_id = None
        user_id_input = input("Введите ID пользователя (оставьте пустым, если нет): ").strip()
        if user_id_input:
            try:
                user_id = int(user_id_input)
                user_query = "SELECT id FROM users WHERE id = ?"
                user_exists = self.db.fetchone(user_query, (user_id,))
                if not user_exists:
                    print(f"Пользователь с ID {user_id} не существует. Задача будет без пользователя.")
                    user_id = None
            except ValueError:
                print("Некорректный ID пользователя. Задача будет без пользователя.")

        query = "INSERT INTO tasks (title, priority, user_id) VALUES (?, ?, ?)"
        params = (title, priority, user_id)

        rowcount = self.db.execute(query, params)

        if rowcount > 0:
            print(f"Задача '{title}' успешно добавлена!")
        else:
            print("Не удалось добавить задачу.")

    def delete_task(self):
        tasks = self.get_all_tasks()
        if not tasks:
            print("Список задач пуст.")
            return

        print("\n🗑УДАЛЕНИЕ ЗАДАЧИ")

        for task in tasks:
            print(task)

        try:
            task_id = int(input("\nВведите ID задачи для удаления: "))

            task_exists = any(task.id == task_id for task in tasks)
            if not task_exists:
                print(f"Задачи с ID {task_id} не существует!")
                return

            confirm = input(f"Вы уверены, что хотите удалить задачу с ID {task_id}? (да/нет): ").lower()
            if confirm not in ["да", "д", "yes", "y"]:
                print("Удаление отменено.")
                return

            query = "DELETE FROM tasks WHERE id = ?"
            rowcount = self.db.execute(query, (task_id,))

            if rowcount > 0:
                print(f"Задача с ID {task_id} успешно удалена!")
            else:
                print(f"Задача с ID {task_id} не найдена.")

        except ValueError:
            print("Пожалуйста, введите корректный числовой ID!")

    def update_task(self):

        tasks = self.get_all_tasks()
        if not tasks:
            print("Список задач пуст.")
            return

        print("\nОБНОВЛЕНИЕ ЗАДАЧИ")

        for task in tasks:
            print(task)

        try:
            task_id = int(input("\nВведите ID задачи для обновления: "))

            selected_task = None
            for task in tasks:
                if task.id == task_id:
                    selected_task = task
                    break

            if not selected_task:
                print(f"Задачи с ID {task_id} не существует!")
                return

            print(f"\nТекущая задача: {selected_task}")
            print("\nВведите новые данные (оставьте пустым, чтобы не менять):")

            new_title = input(f"Новое название [{selected_task.title}]: ").strip()
            if not new_title:
                new_title = selected_task.title

            valid_priorities = ["Низкий", "Средний", "Высокий"]
            new_priority = ""
            while True:
                priority_input = input(f"Новый приоритет [{selected_task.priority}]: ").strip()
                if not priority_input:
                    new_priority = selected_task.priority
                    break
                if priority_input in valid_priorities:
                    new_priority = priority_input
                    break
                print(f"Пожалуйста, введите один из вариантов: {', '.join(valid_priorities)}")

            new_user_id = selected_task.user_id
            user_id_input = input(f"Новый ID пользователя [{selected_task.user_id or 'нет'}]: ").strip()
            if user_id_input:
                try:
                    new_user_id = int(user_id_input)
                    if new_user_id == 0:
                        new_user_id = None
                    elif new_user_id:
                        user_query = "SELECT id FROM users WHERE id = ?"
                        user_exists = self.db.fetchone(user_query, (new_user_id,))
                        if not user_exists:
                            print(f"Пользователь с ID {new_user_id} не существует.")
                            new_user_id = selected_task.user_id
                except ValueError:
                    print("Некорректный ID пользователя. ID не изменен.")
                    new_user_id = selected_task.user_id

            query = "UPDATE tasks SET title = ?, priority = ?, user_id = ? WHERE id = ?"
            params = (new_title, new_priority, new_user_id, task_id)

            rowcount = self.db.execute(query, params)

            if rowcount > 0:
                print(f"Задача с ID {task_id} успешно обновлена!")
            else:
                print(f"Не удалось обновить задачу с ID {task_id}.")

        except ValueError:
            print("Пожалуйста, введите корректный числовой ID!")

    def get_all_users(self):

        query = "SELECT id, username, full_name, created_at FROM users ORDER BY username"
        rows = self.db.fetchall(query)

        users = []
        for row in rows:
            user = User(
                id=row[0],
                username=row[1],
                full_name=row[2],
                created_at=row[3]
            )
            users.append(user)

        return users

    def add_user(self):

        print("\n👤 ДОБАВЛЕНИЕ НОВОГО ПОЛЬЗОВАТЕЛЯ")
        print("=" * 40)

        username = input("Введите логин пользователя: ").strip()
        if not username:
            print("Логин не может быть пустым!")
            return

        check_query = "SELECT id FROM users WHERE username = ?"
        existing_user = self.db.fetchone(check_query, (username,))
        if existing_user:
            print(f"Пользователь с логином '{username}' уже существует!")
            return

        full_name = input("Введите полное имя пользователя: ").strip()
        if not full_name:
            print("Имя не может быть пустым!")
            return

        query = "INSERT INTO users (username, full_name) VALUES (?, ?)"
        rowcount = self.db.execute(query, (username, full_name))

        if rowcount > 0:
            print(f"Пользователь '{username}' успешно добавлен!")
        else:
            print("❌ Не удалось добавить пользователя.")


class App:

    def __init__(self):

        self.db = Database()
        self.manager = TaskManager(self.db)

        if self.db.create_tables():
            print("База данных инициализирована")

            self._create_test_data()

    def _create_test_data(self):

        users_query = "SELECT COUNT(*) FROM users"
        users_count = self.db.fetchone(users_query)[0]

        if users_count == 0:
            test_users = [
                ("admin", "Администратор системы"),
                ("ivanov", "Иван Иванов"),
                ("petrova", "Мария Петрова")
            ]

            for username, full_name in test_users:
                self.db.execute(
                    "INSERT INTO users (username, full_name) VALUES (?, ?)",
                    (username, full_name)
                )

            print("Созданы тестовые пользователи")

        tasks_query = "SELECT COUNT(*) FROM tasks"
        tasks_count = self.db.fetchone(tasks_query)[0]

        if tasks_count == 0:
            test_tasks = [
                ("Изучить ООП в Python", "Высокий", 1),
                ("Сделать домашнее задание", "Средний", 2),
                ("Купить продукты", "Низкий", 3),
                ("Записаться к врачу", "Высокий", None)
            ]

            for title, priority, user_id in test_tasks:
                self.db.execute(
                    "INSERT INTO tasks (title, priority, user_id) VALUES (?, ?, ?)",
                    (title, priority, user_id)
                )

            print("Созданы тестовые задачи")

    def show_menu(self):
        print("🚀 ОБЪЕКТНО-ОРИЕНТИРОВАННЫЙ МЕНЕДЖЕР ЗАДАЧ")
        print("Задачи:")
        print("   1 — Просмотреть все задачи")
        print("   2 — Добавить задачу")
        print("   3 — Удалить задачу")
        print("   4 — Обновить задачу")
        print("\nПользователи:")
        print("   5 — Просмотреть всех пользователей")
        print("   6 — Добавить пользователя")
        print("\nСистема:")
        print("   0 — Выход")

    def run(self):
        print("🎯 ДОБРО ПОЖАЛОВАТЬ В МЕНЕДЖЕР ЗАДАЧ!")

        while True:
            self.show_menu()

            choice = input("\nВыберите пункт меню: ").strip()

            if choice == "1":
                self._view_tasks()
            elif choice == "2":
                self.manager.add_task()
            elif choice == "3":
                self.manager.delete_task()
            elif choice == "4":
                self.manager.update_task()
            elif choice == "5":
                self._view_users()
            elif choice == "6":
                self.manager.add_user()
            elif choice == "0":
                self._exit_program()
                break
            else:
                print("Ошибка: такого пункта меню нет. Попробуйте снова.")

            input("\nНажмите Enter для продолжения...")

    def _view_tasks(self):
        tasks = self.manager.get_all_tasks()

        if not tasks:
            print("\nСписок задач пуст.")
        else:
            print(f"\nВСЕ ЗАДАЧИ (всего: {len(tasks)})")
            for task in tasks:
                print(task)

    def _view_users(self):
        users = self.manager.get_all_users()

        if not users:
            print("\nСписок пользователей пуст.")
        else:
            print(f"\nВСЕ ПОЛЬЗОВАТЕЛИ (всего: {len(users)})")

            for user in users:
                print(user)

    def _exit_program(self):
        print("\nДо свидания! Спасибо за использование менеджера задач!")

if __name__ == "__main__":
    app = App()
    app.run()