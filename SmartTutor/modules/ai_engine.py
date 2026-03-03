import base64
from openai import OpenAI
from pydantic import BaseModel

# Model danych zwracanych przez AI
class TestResult(BaseModel):
    student_name: str
    topic: str
    test_type: str
    level: str
    score_percentage: int
    mistakes_list: list[str]
    feedback_for_student: str

def encode_image(image_file):
    return base64.b64encode(image_file.read()).decode('utf-8')

def analyze_test_image(api_key, uploaded_file, user_topic, user_type, user_level):
    client = OpenAI(api_key=api_key)
    
    uploaded_file.seek(0)
    base64_image = encode_image(uploaded_file)

    # Kryteria według poziomu
    level_instructions = ""
    if user_level in ["A1", "A2"]:
        level_instructions = "Poziom Podstawowy. Bądź wyrozumiały. Ignoruj drobne błędy, jeśli komunikacja jest zachowana. Feedback ma być prosty i krótki."
    elif user_level in ["B1", "B2"]:
        level_instructions = "Poziom Średniozaawansowany. Oczekuj poprawności językowej. Zwracaj uwagę na typowe błędy (false friends, czasy). Wymagaj spójności."
    elif user_level in ["C1", "C2"]:
        level_instructions = "Poziom Zaawansowany/Ekspercki. Bądź bardzo surowy. Każdy niuans, styl, interpunkcja i dobór słownictwa ma znaczenie. Oczekuj naturalności (native-like)."

    # Kryteria według rodzaju zadania
    type_instructions = ""
    if user_type == "Słownictwo":
        type_instructions = """
        To jest test ze SŁOWNICTWA. 
        - Kluczowa jest pisownia (spelling).
        - Jeśli słowo jest nieczytelne lub z błędami literowymi zmieniającymi znaczenie -> błąd.
        - Synonimy są akceptowalne tylko jeśli pasują do kontekstu poziomu.
        - Wynik licz w sposób: liczba złych odpowiedzi dzielona przez liczbe wszystkich przykładów.
        """
    elif user_type == "Gramatyka":
        type_instructions = """
        To jest test z GRAMATYKI.
        - Skup się na strukturach (szyk zdania, końcówki, czasy).
        - Literówki są mniej ważne, chyba że zmieniają formę gramatyczną (np. 'played' vs 'playd').
        - Logiczną spójność stawiamy na drugim miejscu, liczy się poprawność reguł.
        - Wynik licz w sposób: liczba złych odpowiedzi dzielona przez liczbe wszystkich przykładów.
        """
    elif user_type == "Wypowiedź pisemna":
        type_instructions = """
        To jest WYPOWIEDŹ PISEMNA (Esej, E-mail, List).
        - Oceniasz: realizację tematu, spójność i poprawność językową.
        - Bogactwo językowe i struktura tekstu są ważniejsze niż pojedyncze literówki.
        - Maksymalna liczba punktów to 10. Sposób oceniania: 4 punkty za realizacje tematu, 3 punkty za spójność, 3 punkty za poprawność językową.
        """

    # Prompt
    system_prompt = f"""
    Jesteś nauczycielem języka angielskiego. Oceniasz pracę ucznia.
    
    PARAMETRY ZADANIA:
    - Temat: {user_topic}
    - Rodzaj: {user_type}
    - Poziom: {user_level}
    
    TWOJE INSTRUKCJE OCENIANIA (Połącz te dwie reguły):
    A. WYMOGI DLA POZIOMU {user_level}: {level_instructions}
    B. WYMOGI DLA TYPU '{user_type}': {type_instructions}
    
    Zadanie dla Ciebie:
    1. Przeanalizuj obraz pod kątem powyższych kryteriów.
    2. Wypisz listę konkretnych błędów.
    3. Wystaw ocenę procentową (bądź sprawiedliwy wg kryteriów poziomu).
    4. Napisz krótki feedback skierowany do nauczyciela. 
    """

    response = client.beta.chat.completions.parse(
        model="gpt-5", 
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": [
                {"type": "text", "text": "Oceń tę pracę."},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
            ]}
        ],
        response_format=TestResult,
    )
    
    result = response.choices[0].message.parsed
    
    # Nadpisujemy metadane
    result.topic = user_topic
    result.test_type = user_type
    result.level = user_level
    
    return result


def generate_custom_exercises(api_key, topic, exercise_type, level):
    client = OpenAI(api_key=api_key)
    
    type_instruction = ""
    
    if exercise_type == "Wypowiedź pisemna":
        word_limit = "50-80 words"
        if level in ["B1", "B2"]:
            word_limit = "120-180 words"
        elif level in ["C1", "C2"]:
            word_limit = "200-280 words"
            
        type_instruction = f"""
        Stwórz temat do wypowiedzi pisemnej związanej z: '{topic}'.
        1. Określ typ tekstu (e-mail, opis sytuacji, krótki artykuł, list).
        2. Podaj 3 wytyczne do treści wypracowania, które uczeń musi uwzględnić.
        3. Określ limit słów odpowiedni do poziomu: {word_limit}.
        4. Zasugeruj styl językowy: formalny lub nieformalny, adekwatny do poziomu.
        5. Nie podawaj przykładowej odpowiedzi.
        """

    elif exercise_type == "Słownictwo":
        type_instruction = f"""
        Stwórz 3 zadania ze słownictwa na temat: '{topic}', poziom: {level}. Dodatkowo test powinien zawierać 10-15 słów do przetłumaczenia z polskiego na angielski.
        1. Zadanie typu: "Match the words with definitions" lub "Translate".
        2. Zadanie typu: "Complete the sentences with the correct word" (skup się na znaczeniu, nie gramatyce).
        3. Zadanie typu: "Synonyms/Antonyms".
        
        Ważne:
        - Nie rób zadań na czasy gramatyczne.
        - Nie podawaj klucza odpowiedzi.
        """

    elif exercise_type == "Gramatyka":
        type_instruction = f"""
        Stwórz zestaw 3 ćwiczeń gramatycznych na temat: '{topic}', poziom: {level}.
        1. Zadanie typu: "Put the verbs in brackets into the correct form".
        2. Zadanie typu: "Choose the correct option (A/B/C)" lub "Correct the mistakes".
        3. Zadanie typu: "Transform the sentences".
        
        Ważne:
        - Skup się na poprawności konstrukcji, czasów i form.
        - Nie podawaj klucza odpowiedzi.
        """
    elif exercise_type == "Poprawa":
        type_instruction = f"""
        Stwórz zestaw zadań (maksymalnie 4), które pomogą uczniowi przećwiczyć błędy jakie popełniał do tej pory.
        
        Oto lista błędów, które uczeń popełnił w przeszłości: 
        '{topic}' Poziom ucznia: {level}.

        Ważne:
        - Nie wymyślaj nowych tematów. Pracuj na dostarczonym materiale błędów.
        - Nie twórz zadań opartych 1:1 na konkretnych błędach ucznia. Zamiast tego wykorzystaj je do zidentyfikowania ogólnych obszarów trudności i przygotuj nowe zadania ćwiczące te obszary w innym kontekście.
        - Jeśli błędy dotyczą słownictwa, stwórz typowe zadanie na tłumaczenie z polskiego na angielski.
        - Nie podawaj klucza odpowiedzi.
        - W teście mają znajdować się tylko i wyłącznie zadania.
        """

    # Wywołanie API
    response = client.chat.completions.create(
        model="gpt-5-mini",
        messages=[
            {
                "role": "system", 
                "content": f"Jesteś nauczycielem angielskiego. Tworzysz materiały dydaktyczne dla ucznia na poziomie {level}. Język instrukcji: Angielski."
            },
            {
                "role": "user", 
                "content": type_instruction
            }
        ]
    )
    return response.choices[0].message.content