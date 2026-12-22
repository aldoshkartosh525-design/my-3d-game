import os
import time
from google import genai
from google.genai import types

API_KEY = os.environ["GEMINI_API_KEY"]
OUTPUT_FILE = "index.html"
PASSES = 15           # 1-й проход создаёт игру с нуля, остальные 14 прокачивают графику
DELAY_SECONDS = 50    # Пауза между запросами

# Официальный ID модели Gemini Helium
MODEL_ID = "gemini-helium"

GAME_IDEA = """
Атмосферный 3D-хоррор от первого лица на Three.js (один HTML-файл).
Локация: густой ночной лес и мрачное двухэтажное заброшенное здание с коридорами, комнатами и подвалом.
Сюжет и геймплей: игрок исследует заброшку, ищет 5 старых кассет/ключей, чтобы открыть выход, пока по локации бродит высокий жуткий монстр с длинными конечностями (Cartoon Cat) с анимацией ходьбы и погони.
Управление: удобное сенсорное управление для смартфона (виртуальный джойстик движения слева, поворот камеры свайпом справа, кнопки фонарика и бега) + поддержка клавиатуры/мыши и авто-адаптация под горизонтальный экран (landscape).
"""

client = genai.Client(api_key=API_KEY)

STAGES = [
    "Улучши настройку WebGLRenderer: добавь ACESFilmicToneMapping, мягкие тени PCFSoftShadowMap, плотный атмосферный туман и реалистичное окружение через PMREMGenerator. Не удаляй игровую логику.",
    "Замени простые однотонные материалы на PBR (MeshStandardMaterial / MeshPhysicalMaterial) и напиши процедурную генерацию текстур (albedo, roughnessMap, bumpMap) через HTML5 Canvas для пола, стен, коры деревьев, ржавого металла и дерева.",
    "Усложни геометрию 3D-моделей и окружения: сделай детализированного монстра с плавными скелетными/иерархическими анимациями, а также добавь мебель, разбитые окна, трубы, провода, деревья с ветвями и мелкий мусор.",
    "Прокачай освещение и постобработку: добавь объемный свет, мерцающие люминесцентные лампы, мощный динамический фонарик с тенями, EffectComposer с UnrealBloomPass и легкой виньеткой.",
    "Добавь живую атмосферу: системы частиц (пыль в лучах света, туман у земли, искры), плавную тряску камеры при ходьбе и беге, жуткие процедурные звуки и шаги через Web Audio API, а также полировку интерфейса."
]

def extract_html(text: str) -> str:
    if "```html" in text:
        return text.split("```html", 1)[1].split("```", 1)[0].strip()
    if "```" in text:
        return text.split("```", 1)[1].split("```", 1)[0].strip()
    return text.strip()

current_code = ""

for step in range(1, PASSES + 1):
    print(f"\n--- Проход {step}/{PASSES} (Модель: {MODEL_ID}) ---")

    if not current_code:
        print("Генерирую базовую 3D-игру с нуля...")
        prompt = f"""
Ты — ведущий 3D-графический программист Three.js / WebGL.
Создай с нуля полноценную, рабочую однофайловую HTML-игру по описанию:
{GAME_IDEA}

ЖЕСТКИЕ ПРАВИЛА:
1. Верни ТОЛЬКО полный, рабочий код HTML-файла целиком, без сокращений.
2. Подключи Three.js через рабочий CDN (например, jsdelivr или unpkg) или ES modules importmap.
3. Все текстуры и звуки генерируй процедурно в коде, без внешних битых ссылок.
4. Сразу сделай чистую архитектуру кода, чтобы в следующих шагах было легко наращивать детализацию графики.
"""
    else:
        stage_task = STAGES[(step - 2) % len(STAGES)]
        print(f"Улучшаю слой графики: {stage_task[:65]}...")
        prompt = f"""
Ты — ведущий 3D-графический программист Three.js / WebGL.
Перед тобой однофайловая HTML-игра. Выполни следующую задачу по улучшению графики:
{stage_task}

ЖЕСТКИЕ ПРАВИЛА:
1. Верни ТОЛЬКО полный, рабочий код HTML-файла целиком, без сокращений и комментариев вроде "// остальной код без изменений".
2. Сохрани всю текущую механику, сюжет, ИИ монстра и сенсорное управление для телефона.
3. Не используй внешние битые ссылки на текстуры — всё генерируй процедурно в коде.

ТЕКУЩИЙ КОД ИГРЫ:
```html
{current_code}
```
"""

    try:
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=65536,
                thinking_config=types.ThinkingConfig(thinking_level="high"),
            )
        )
        new_code = extract_html(response.text)

        min_len = 3000 if not current_code else int(len(current_code) * 0.85)
        if len(new_code) >= min_len and "</html>" in new_code.lower():
            current_code = new_code
            with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
                out.write(current_code)
            print(f"Шаг {step} сохранён! Размер index.html: {len(current_code)} символов.")
        else:
            print(f"Шаг {step}: ответ обрезался, оставляю предыдущую версию.")

    except Exception as e:
        print(f"Ошибка на шаге {step}: {e}. Пауза 90 сек...")
        time.sleep(90)
        continue

    if step < PASSES:
        time.sleep(DELAY_SECONDS)
