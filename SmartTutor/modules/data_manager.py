import pandas as pd
import os
from datetime import datetime

DB_FILE = 'data/gradebook.csv'

# Upewniamy się, że folder data istnieje
os.makedirs('data', exist_ok=True)

def save_to_csv(result_object):
    # Zamieniamy listę błędów na jeden string z separatorem " | "
    mistakes_string = " | ".join(result_object.mistakes_list)

    new_data = {
        "Data": datetime.now().strftime("%Y-%m-%d"),
        "Uczeń": result_object.student_name,
        "Temat": result_object.topic,
        "Rodzaj": result_object.test_type,
        "Wynik %": result_object.score_percentage,
        "Błędy_Raw": mistakes_string,
        "Feedback": result_object.feedback_for_student
    }

    # Jeśli plik nie istnieje, tworzymy go z nagłówkami
    if not os.path.exists(DB_FILE):
        df = pd.DataFrame(columns=new_data.keys())
        df.to_csv(DB_FILE, index=False)
    
    # Dopisanie nowego wiersza
    df = pd.read_csv(DB_FILE)
    new_row_df = pd.DataFrame([new_data])
    df = pd.concat([df, new_row_df], ignore_index=True)
    df.to_csv(DB_FILE, index=False)
    
    return "Zapisano pomyślnie w bazie!"

# Wczytuje całą hisotrie ocen
def load_history():
    if os.path.exists(DB_FILE):
        return pd.read_csv(DB_FILE)
    return pd.DataFrame()

# Pobiera błędy ucznia z historii
def get_student_mistakes(student_name):
    if not os.path.exists(DB_FILE):
        return []
    
    df = pd.read_csv(DB_FILE)
    student_data = df[df['Uczeń'] == student_name]
    
    all_mistakes = []
    for mistakes_str in student_data['Błędy_Raw'].dropna():
        if isinstance(mistakes_str, str):
            lista = mistakes_str.split(" | ")
            all_mistakes.extend(lista)
            
    return list(set(all_mistakes)) # set usuwa duplikaty