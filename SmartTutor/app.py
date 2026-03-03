import streamlit as st
import altair as alt
import pandas as pd
import time
from modules.ai_engine import analyze_test_image, generate_custom_exercises, TestResult
from modules.data_manager import save_to_csv, load_history, get_student_mistakes
from modules.pdf_gen import create_homework_pdf

st.set_page_config(
    page_title="Smart English Tutor",
    page_icon="🎓",
    layout="wide")

st.title("Smart English Tutor")

# Obsługa API
api_key = None
if "OPENAI_API_KEY" in st.secrets:
    api_key = st.secrets["OPENAI_API_KEY"]
else:
    with st.sidebar:
        api_key = st.text_input("Podaj klucz OpenAI API", type="password")

# Zakładki aplikacji
tab1, tab2 = st.tabs(["📝 Konfiguracja i Test", "📊 Profil Ucznia"])

# Zakładka 1: Konfiguracja testu i ocenianie
with tab1:
    st.header("1. Konfiguracja Testu")
    
    # Wybór ucznia
    df_history = load_history()
    existing_students = []
    if not df_history.empty:
        existing_students = sorted(df_history['Uczeń'].unique().tolist())
    
    options = ["➕ Dodaj nowego ucznia..."] + existing_students
    selected_option = st.selectbox("Wybierz ucznia:", options)
    
    final_student_name = ""
    if selected_option == "➕ Dodaj nowego ucznia...":
        col_new1, col_new2 = st.columns([3, 1])
        with col_new1:
            final_student_name = st.text_input("Imię i nazwisko:")
        with col_new2:
            st.write("")
            st.write("")
            if st.button("Zapisz profil"):
                if final_student_name:
                    # Tworzymy wpis rejestracyjny, aby dodać ucznia do bazy"
                    dummy = TestResult(
                        student_name=final_student_name, topic="Rejestracja", test_type="Info", 
                        level="N/A", score_percentage=0, mistakes_list=[], feedback_for_student="Profil utworzony."
                    )
                    save_to_csv(dummy)
                    st.toast(f"Dodano ucznia: {final_student_name}!", icon="✅")
                    time.sleep(2)   # Czekamy, aby odczytać komunikat
                    st.rerun()      # Odświeżamy
                    # --------------------
                else:
                    st.toast(f"Nie wpisano imienia ucznia!", icon="❌")
                    time.sleep(2)
                    st.rerun()      

    else:
        final_student_name = selected_option

    st.divider()
    
    # Szczegóły testu
    st.header("2. Parametry oceniania")
    
    c1, c2, c3 = st.columns(3)
    with c1:
        test_topic = st.text_input("Temat:")
    with c2:
        test_type = st.selectbox(
            "Rodzaj:", 
            ["Słownictwo", "Gramatyka", "Wypowiedź pisemna"] 
        )
    with c3:
        test_level = st.selectbox("Poziom (CEFR):", ["A1", "A2", "B1", "B2", "C1", "C2"])

    st.divider()

    # Dodanie zdjęcia
    st.header("3. Wgraj zdjęcie")
    
    # Przechowuje wynik testu w pamięci sesji Streamlit
    if 'result' not in st.session_state:
        st.session_state.result = None

    uploaded_file = st.file_uploader("Wybierz plik", type=['jpg', 'png', 'jpeg'])

    if uploaded_file and api_key:
        if not final_student_name or not test_topic:
            st.warning("⚠️ Uzupełnij imię i temat!")
        else:
            if st.button("🔍 Sprawdź test"):
                with st.spinner(f'Oceniam poziom {test_level}...'):
                    try:
                        ai_result = analyze_test_image(api_key, uploaded_file, test_topic, test_type, test_level)
                        ai_result.student_name = final_student_name
                        st.session_state.result = ai_result
                        st.toast("Gotowe!")
                    except Exception as e:
                        st.error(f"Błąd: {e}")

    # Wyniki testu
    if st.session_state.result:
        res = st.session_state.result
        
        st.divider()
        st.subheader(f"Wynik: {res.student_name}")
        
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Wynik", f"{res.score_percentage}%")
        m2.metric("Temat", res.topic)
        m3.metric("Rodzaj", res.test_type)
        m4.metric("Poziom", res.level)
        
        st.error("❌ Błędy:")
        for mistake in res.mistakes_list:
            st.write(f"• {mistake}")
            
        st.info(f"💡 Feedback: {res.feedback_for_student}")
        
        if st.button("💾 Zapisz w bazie"):
            save_to_csv(res)
            st.success("Zapisano!")

# Zakładak 2: Profil ucznia
with tab2:
    st.header("Cyfrowa Teczka Ucznia")
    df = load_history()
    
    if df.empty:
        st.warning("Baza danych jest pusta.")
    else:
        # Wybór ucznia
        all_students = sorted(df['Uczeń'].unique().tolist())
        sel_student = st.selectbox("Wybierz ucznia:", all_students)
        
        # Filtrujemy dane dla tego ucznia
        raw_df = df[df['Uczeń'] == sel_student]
        # Sortujemy od najnowszych
        raw_df = raw_df.sort_values(by="Data", ascending=False)
        
        # Oddzielamy wpis rejestracyjny od prawdziwych testów
        stats_df = raw_df[raw_df['Rodzaj'] != 'Info']
        
        st.divider()
        
        # Ogólne statystyki
        col1, col2 = st.columns(2)
        if not stats_df.empty:
            c_avg = stats_df['Wynik %'].mean()
            col1.metric("Średnia ocen", f"{c_avg:.1f}%")
            col2.metric("Liczba testów", len(stats_df))
            
            st.subheader("📈 Postępy w czasie")
            # Przygotowanie danych pod wykres
            # Najpierw najstarsze wpisy, żeby wykres szedł od lewej do prawej
            chart_data = stats_df.sort_values(by="Data", ascending=True).reset_index(drop=True)
            
            # Kolumna nr, która po prostu liczy testy
            chart_data['Nr'] = chart_data.index + 1
            
            # Rysowanie wykresu
            chart = alt.Chart(chart_data).mark_line(point=alt.OverlayMarkDef(size=100, filled=True)).encode(
                # Oś X: Nr
                x=alt.X('Nr:O', title='Kolejny test'),
                
                # Oś Y: Wynik
                y=alt.Y('Wynik %:Q', title='Wynik (%)', scale=alt.Scale(domain=[0, 100])),
                
                # Co widać po najechaniu myszką na punkt w wykresie
                tooltip=[
                    'Nr:O',
                    'Data:T',      
                    'Temat:N',     
                    'Rodzaj:N',    
                    'Wynik %:Q',
                    'Poziom:N'
                ]
            ).properties(
                height=300
            ).interactive()
            
            st.altair_chart(chart, use_container_width=True)
        else:
            st.info("Brak rozwiązanych testów dla tego ucznia.")

        st.divider()

        # Historia testów
        st.subheader("🗂️ Lista Testów (Kliknij poniżej, aby zobaczyć błędy)")
        
        display_cols = ['Data', 'Temat', 'Rodzaj', 'Poziom', 'Wynik %']

        # Sprawdzamy, które kolumny istnieją w stats_df
        existing_cols = [c for c in display_cols if c in stats_df.columns]
        
        if stats_df.empty:
             st.info("Uczeń jest w bazie, ale nie ma jeszcze rozwiązanych testów.")
        else:
            st.dataframe(
                stats_df[existing_cols],
                use_container_width=True,
                hide_index=True
            )
        
        # Szczegóły wybranego testu
        st.subheader("🔍 Szczegóły wybranego testu")
        
        test_options = {}
        for index, row in stats_df.iterrows():
            label = f"{row['Data']} | {row['Temat']} ({row['Wynik %']}%)"
            test_options[label] = index
            
        selected_label = st.selectbox("Wybierz test z listy, aby zobaczyć detale:", list(test_options.keys()))
        
        if selected_label:
            # Pobieramy pełny wiersz danych na podstawie wyboru
            original_index = test_options[selected_label]
            selected_row = raw_df.loc[original_index]
            
            # Karta testu
            with st.container(border=True):
                c_header, c_score = st.columns([3, 1])
                c_header.markdown(f"### 📄 {selected_row['Temat']}")
                c_header.caption(f"Rodzaj: {selected_row['Rodzaj']}")
                
                # Kolorowanie wyniku
                score = selected_row['Wynik %']
                if score >= 90: c_score.success(f"{score}%")
                elif score >= 50: c_score.warning(f"{score}%")
                else: c_score.error(f"{score}%")

                st.markdown("---")
                
                # "Rozpakowanie" błędów
                raw_mistakes = str(selected_row['Błędy_Raw'])
                
                if raw_mistakes and raw_mistakes != "nan":
                    st.write("**❌ Lista błędów:**")
                    # Rozdzielamy tekst po znaku " | " który dodaliśmy przy zapisie
                    mistakes_list = raw_mistakes.split(" | ")
                    
                    for m in mistakes_list:
                        if m.strip(): # Jeśli błąd nie jest pusty
                            st.error(f"• {m}")
                else:
                    st.success("🎉 Brak błędów w tym teście!")

                st.markdown("---")
                st.write("**💡 Feedback AI:**")
                st.info(selected_row['Feedback'])

        # Generowanie materiałów
        st.divider()
        with st.expander("🛠️ Generator Materiałów", expanded=False):
            st.write(f"Przygotuj zadania dla ucznia: **{sel_student}**")
            
            # Dodajemy key, żeby radio nie konfliktowało z niczym innym
            mode = st.radio("Źródło:", ["🔄 Z historii błędów", "✨ Własny temat"], horizontal=True, key="gen_mode_radio")

            if 'gen_pdf' not in st.session_state: st.session_state.gen_pdf = None

            # Tryb 1: Z historii
            if mode == "🔄 Z historii błędów":
                col_h1, col_h2 = st.columns([3, 1])
                with col_h1:
                    st.info("System stworzy zadania naprawcze na podstawie błędów.")
                with col_h2:
                    history_level = st.selectbox("Poziom zadań:", ["A1", "A2", "B1", "B2", "C1", "C2"], index=2, key="hist_level_select")

                if st.button("Generuj PDF z zaległości", key="btn_hist_gen"):
                    all_mistakes = get_student_mistakes(sel_student)
                    if not all_mistakes:
                        st.warning("Brak błędów!")
                    else:
                        with st.spinner("Generuję..."):
                            mistakes_str = ", ".join(all_mistakes[:10]) 
                            
                            exercises_text = generate_custom_exercises(
                                api_key, 
                                topic=f"Poprawa błędów: {mistakes_str}", 
                                exercise_type="Poprawa",
                                level=history_level
                            )
                            
                            pdf_data = create_homework_pdf(sel_student, exercises_text)
                            st.session_state.gen_pdf = pdf_data
                            st.session_state.pdf_name = f"{sel_student}_powtorka.pdf"
                            st.rerun()

            else:
                c1, c2, c3 = st.columns([2, 1, 1])
            
                with c1:
                    custom_topic = st.text_input("Temat:", key="custom_topic_input")
                
                with c2:
                    ex_type = st.selectbox("Typ:", ["Słownictwo", "Gramatyka", "Wypowiedź pisemna"], key="custom_type_select")
                
                with c3:
                    ex_level = st.selectbox("Poziom:", ["A1", "A2", "B1", "B2", "C1", "C2"], key="custom_level_select")

                if st.button("Generuj materiały", key="btn_custom_gen"):
                    if custom_topic:
                        with st.spinner(f"Tworzę zadanie ({ex_type}, {ex_level})..."):
                            exercises_text = generate_custom_exercises(
                                api_key, 
                                topic=custom_topic, 
                                exercise_type=ex_type, 
                                level=ex_level
                            )
                            
                            # Tworzymy PDF
                            info_lines = [f"Topic: {custom_topic}", f"Level: {ex_level}", f"Type: {ex_type}"]
                            
                            pdf_data = create_homework_pdf(
                                sel_student,
                                mistakes=info_lines, 
                                exercises_text=exercises_text
                            )
                            
                            st.session_state.gen_pdf = pdf_data
                            st.session_state.pdf_name = f"{sel_student}_{custom_topic}.pdf"
                            st.rerun()
                    else:
                        st.warning("Wpisz temat!")

            if st.session_state.gen_pdf:
                st.download_button("⬇️ Pobierz PDF", st.session_state.gen_pdf, st.session_state.pdf_name, "application/pdf")