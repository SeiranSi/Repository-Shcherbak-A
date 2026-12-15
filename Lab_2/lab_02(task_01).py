# Завдання 1: Аналізатор лог-файлів

def analyze_log_file(log_file_path):
    status_codes_dict = {}

    try:
        with open(log_file_path, "r", encoding="utf-8") as file:
            for line in file:
                parts = line.split('"')

                if len(parts) > 2:
                    response = parts[2].split()

                    if len(response) >= 2:
                        code = response[0]

                        status_codes_dict[code] = status_codes_dict.get(code, 0) + 1
        return status_codes_dict

    except FileNotFoundError:
        print(f"Файл {log_file_path} не знайдено")

    except OSError as error:
        print("Помилка читання файлу:", error)


print(analyze_log_file("apache_logs.txt"))