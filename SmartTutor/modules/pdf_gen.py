# modules/pdf_gen.py
from fpdf import FPDF
import os

def create_homework_pdf(student_name, exercises_text):
    pdf = FPDF()
    pdf.add_page()
    
    font_path = 'DejaVuSans.ttf'
    
    if os.path.exists(font_path):
        # Rejestrujemy czcionkę, która obsługuje UTF-8
        pdf.add_font('DejaVu', '', font_path, uni=True)
        pdf.set_font('DejaVu', '', 12)
    else:
        # Zabezpieczenie
        print("⚠️ Brak pliku DejaVuSans.ttf! Polskie znaki nie będą działać.")
        pdf.set_font("Arial", size=12)
        # Usuwamy polskie znaki z tekstu, żeby nie robiły "krzaczków"
        exercises_text = exercises_text.encode('latin-1', 'replace').decode('latin-1')
        student_name = student_name.encode('latin-1', 'replace').decode('latin-1')

    # Nagłówek
    pdf.set_font_size(16)
    pdf.cell(0, 10, txt=f"Zadania dla: {student_name}", ln=1, align='C')
    pdf.ln(10)
    
    # Treść zadań
    pdf.set_font_size(11)
    pdf.multi_cell(0, 8, txt=exercises_text)
    
    return pdf.output(dest='S').encode('latin-1', errors='ignore') 