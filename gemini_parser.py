import zipfile
import os
import re
from bs4 import BeautifulSoup

# Configurações
OUTPUT_FILE = 'gemini_full_backup.org'
# O caminho interno padrão do Google Takeout
INTERNAL_PATH = 'Takeout/My Activity/Gemini Apps/MyActivity.html'

def detect_language(text):
    text_lower = text.lower()
    if any(k in text_lower for k in ['import ', 'export ', 'const ', 'create<']): return 'typescript'
    if any(k in text_lower for k in ['fn main', 'let mut', 'use std']): return 'rust'
    if 'def ' in text_lower and ':' in text_lower: return 'python'
    return 'text'

def format_code_element(element):
    code_content = element.get_text().strip()
    is_filename = re.search(r'^\.?\w+\.\w{2,4}$', code_content)
    word_count = len(code_content.split())
    
    if "\n" not in code_content and (word_count <= 3 or is_filename):
        return f" ~{code_content}~ "
    else:
        lang = detect_language(code_content)
        return f"\n#+BEGIN_SRC {lang}\n{code_content}\n#+END_SRC\n\n"

def process_html(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    entries = soup.find_all('div', class_='mdl-grid')
    output = []
    
    for entry in entries:
        content_cell = entry.find('div', class_='content-cell')
        if not content_cell: continue

        header_node = content_cell.find(string=re.compile("Prompted"))
        if not header_node: continue
        
        prompt_text = header_node.replace("Prompted\xa0", "").strip()
        date_text = header_node.find_next(string=True).strip()

        output.append(f"* {prompt_text[:60]}...")
        output.append(f":PROPERTIES:\n:DATE: {date_text}\n:END:")
        output.append(f"** Prompt\n{prompt_text}\n")
        output.append(f"** Resposta")

        resp_text = ""
        for child in content_cell.children:
            if child.name == 'p':
                p_text = ""
                for part in child.contents:
                    if hasattr(part, 'name') and part.name in ['code', 'span']:
                        p_text += format_code_element(part)
                    else:
                        p_text += str(part.get_text() if hasattr(part, 'get_text') else part)
                resp_text += f"{p_text.strip()}\n\n"
            elif child.name in ['pre', 'code']:
                resp_text += format_code_element(child)
        
        output.append(resp_text)
        output.append("-" * 30 + "\n")
    
    return "\n".join(output)

def main():
    # Procura o zip do takeout na pasta atual
    zips = [f for f in os.listdir('.') if f.endswith('.zip') and 'takeout' in f.lower()]
    
    if not zips:
        print("[-] Nenhum arquivo 'takeout-*.zip' encontrado na pasta.")
        return

    target_zip = zips[0]
    print(f"[+] Lendo {target_zip}...")

    try:
        with zipfile.ZipFile(target_zip, 'r') as z:
            if INTERNAL_PATH in z.namelist():
                with z.open(INTERNAL_PATH) as f:
                    html_content = f.read().decode('utf-8')
                    print("[+] HTML localizado. Processando...")
                    org_data = process_html(html_content)
                    
                    with open(OUTPUT_FILE, 'w', encoding='utf-8') as out:
                        out.write(f"#+TITLE: Gemini Full Archive\n#+FILETAGS: :archive:gemini:\n\n")
                        out.write(org_data)
                    
                    print(f"[!] Sucesso! Arquivo '{OUTPUT_FILE}' gerado.")
            else:
                print(f"[-] Erro: Não encontrei '{INTERNAL_PATH}' dentro do zip.")
                print("Verifique se você selecionou 'My Activity' corretamente no Takeout.")
    except Exception as e:
        print(f"[-] Erro crítico: {e}")

if __name__ == "__main__":
    main()
