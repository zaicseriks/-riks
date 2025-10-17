import os
import json
import google.generativeai as genai
from pathlib import Path


API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("Lūdzu, iestatiet GEMINI_API_KEY vidi mainīgo")

genai.configure(api_key=API_KEY)
MODEL = "gemini-2.5-flash"


Path("outputs").mkdir(exist_ok=True)

def read_file(filepath):
    """Nolasa teksta failu"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f" Fails nav atrasts: {filepath}")
        return None

def create_prompt(jd_text, cv_text):
    """Izveido oriģinālu Gemini promptu CV vērtēšanai"""
    return f"""Tu esi HR eksperts, kurš vērtē kandidātu atbilstību darba pozīcijai.

DARBA APRAKSTS:
{jd_text}

---

KANDIDĀTA CV:
{cv_text}

---

UZDEVUMS:
Salīdzini kandidāta CV ar darba aprakstu un sniedi detalizētu novērtējumu JSON formātā.

Atbildi TIKAI ar JSON (bez papildu teksta):
{{
  "match_score": <skaitlis 0-100>,
  "summary": "<īss apraksts, cik labi CV atbilst JD>",
  "strengths": [
    "<prasme/pieredze, kas atbilst JD>",
    "<vēl viena prasme>"
  ],
  "missing_requirements": [
    "<svarīga JD prasība, kas trūkst CV>",
    "<vēl viena prasība>"
  ],
  "verdict": "<strong match | possible match | not a match>"
}}

Vērtēšanas kritēriji:
- Strong match (85-100): Vairums prasību atbilst
- Possible match (60-84): Daļēji atbilst, bet ir trūkumi
- Not a match (<60): Maz atbilstības"""

def evaluate_cv(jd_text, cv_text, cv_number):
    
    prompt = create_prompt(jd_text, cv_text)
    
    print(f" Vērtēju CV {cv_number}...")
    
    try:
        response = genai.GenerativeModel(
            model_name=MODEL,
            generation_config=genai.types.GenerationConfig(temperature=0.3)
        ).generate_content(prompt)
        
        
        response_text = response.text.strip()
        
        
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]
        response_text = response_text.strip()
        
        result = json.loads(response_text)
        return result
    except json.JSONDecodeError as e:
        print(f" JSON dekodēšanas kļūda: {e}")
        return None
    except Exception as e:
        print(f" Kļūda izsaucot Gemini: {e}")
        return None

def generate_html_report(cv_data, cv_number, jd_filename, cv_filename):
    """Ģenerē HTML pārskatu"""
    match_score = cv_data.get("match_score", 0)
    verdict = cv_data.get("verdict", "unknown").upper()
    summary = cv_data.get("summary", "")
    strengths = cv_data.get("strengths", [])
    missing = cv_data.get("missing_requirements", [])
    
    
    if verdict == "STRONG MATCH":
        color = "#28a745"
        bg_color = "#e8f5e9"
    elif verdict == "POSSIBLE MATCH":
        color = "#ff9800"
        bg_color = "#fff3e0"
    else:
        color = "#dc3545"
        bg_color = "#ffebee"
    
    html = f"""<!DOCTYPE html>
<html lang="lv">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CV Vērtējums - Kandidāts {cv_number}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }}
        .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .header {{ border-bottom: 3px solid {color}; padding-bottom: 15px; margin-bottom: 20px; }}
        h1 {{ color: {color}; margin: 0; }}
        .meta {{ color: #666; font-size: 14px; margin-top: 5px; }}
        .score-box {{ background-color: {bg_color}; border-left: 5px solid {color}; padding: 15px; margin: 20px 0; border-radius: 4px; }}
        .score {{ font-size: 36px; font-weight: bold; color: {color}; }}
        .verdict {{ font-size: 18px; color: {color}; font-weight: bold; margin-top: 10px; }}
        .summary {{ font-size: 16px; line-height: 1.6; margin: 20px 0; color: #333; }}
        .section {{ margin: 25px 0; }}
        .section-title {{ font-size: 18px; font-weight: bold; color: #333; border-bottom: 2px solid #ddd; padding-bottom: 8px; }}
        ul {{ margin: 15px 0; padding-left: 25px; }}
        li {{ margin: 10px 0; line-height: 1.5; }}
        .positive {{ color: #28a745; }}
        .negative {{ color: #dc3545; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>CV Vērtējuma Pārskats</h1>
            <div class="meta">Kandidāts: {cv_number} | Darba apraksts: {jd_filename} | CV fails: {cv_filename}</div>
        </div>
        
        <div class="score-box">
            <div class="score">{match_score}/100</div>
            <div class="verdict">{verdict}</div>
        </div>
        
        <div class="summary">
            <strong>Kopsavilkums:</strong><br>{summary}
        </div>
        
        <div class="section">
            <div class="section-title">✓ Stiprās puses</div>
            <ul>
"""
    
    for strength in strengths:
        html += f'                <li class="positive">{strength}</li>\n'
    
    html += """            </ul>
        </div>
        
        <div class="section">
            <div class="section-title">✗ Trūkstošas prasības</div>
            <ul>
"""
    
    for missing_req in missing:
        html += f'                <li class="negative">{missing_req}</li>\n'
    
    html += """            </ul>
        </div>
    </div>
</body>
</html>"""
    
    return html

def main():
    """Galvenā funkcija"""
    print(" AI darbināts CV vērtētājs sākas...\n")
    
    
    jd_text = read_file("sample_inputs/jd.txt")
    if not jd_text:
        return
    
    print(f" Darba apraksts nolasīts ({len(jd_text)} rakstzīmes)\n")
    

    for cv_num in [1, 2, 3]:
        cv_file = f"sample_inputs/cv{cv_num}.txt"
        cv_text = read_file(cv_file)
        
        if not cv_text:
            continue
        
        print(f" CV {cv_num} nolasīts ({len(cv_text)} rakstzīmes)")
        
       
        result = evaluate_cv(jd_text, cv_text, cv_num)
        
        if result:
            json_file = f"outputs/cv{cv_num}.json"
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f" JSON saglabāts: {json_file}")
            
            html_content = generate_html_report(result, cv_num, "jd.txt", cv_file)
            html_file = f"outputs/cv{cv_num}_report.html"
            with open(html_file, "w", encoding="utf-8") as f:
                f.write(html_content)
            print(f" HTML pārskats saglabāts: {html_file}")
            print(f"   Atbilstības līmenis: {result['match_score']}/100 ({result['verdict']})\n")
        else:
            print(f" Neizdevās vērtēt CV {cv_num}\n")
    
    print(" Visi CV novērtēti! Rezultāti saglabāti outputs/ mapē.")

if __name__ == "__main__":
    main()