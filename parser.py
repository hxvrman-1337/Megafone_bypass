import base64
import re
import os
import json
from playwright.sync_api import sync_playwright

MASK = "777"
URL_PAGE = "https://klg.shop.megafon.ru/connect/chnumber/lnumber"
API_ENDPOINT = "/api/msisdn/msisdn"

def run():
    with sync_playwright() as p:
        print("Подключаемся к твоему реальному Chrome (Порт 9222)...")
        try:
            # Подключаемся к уже открытому тобой браузеру
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
        except Exception as e:
            print(f"❌ Не удалось подключиться к Chrome: {e}")
            print("Убедись, что ты запустил Chrome через команду с портом 9222 и закрыл прошлые процессы.")
            return

        # Берем открытый контекст
        context = browser.contexts[0]
        page = context.new_page()

        print(f"Переходим на сайт: {URL_PAGE}")
        page.goto(URL_PAGE, wait_until="domcontentloaded", timeout=60000)
        
        captured_data = {"status": None, "text": ""}

        def handle_response(response):
            if API_ENDPOINT in response.url:
                try:
                    captured_data["status"] = response.status
                    captured_data["text"] = response.text()
                except Exception:
                    pass

        page.on("response", handle_response)

        print("Ожидаем появление формы ввода номера...")
        page.wait_for_selector("input#favoriteNumber", timeout=15000)
        page.wait_for_timeout(1000)
        
        print(f"Вводим маску '{MASK}'...")
        input_field = page.locator("input#favoriteNumber")
        input_field.click()
        
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type(MASK, delay=150) 
        
        page.wait_for_timeout(1000)
        
        print("Нажимаем на кнопку 'Подобрать'...")
        submit_button = page.locator("div[class*='InputBlock_buttonWrapper'] button, button:has-text('Подобрать')").first
        submit_button.click()

        print("Ожидаем перехвата ответа...")
        page.wait_for_timeout(7000)

        status = captured_data["status"]
        text = captured_data["text"]

        if status == 200:
            print("🎉 ПОБЕДА! Запрос выполнен через реальный Chrome и успешно перехвачен!")
            try:
                res_json = json.loads(text)
                with open("numbers.json", "w", encoding="utf-8") as f:
                    json.dump(res_json, f, ensure_ascii=False, indent=4)
                print("Данные сохранены в 'numbers.json'. Проверяй файл!")
            except Exception as e:
                print(f"Ошибка парсинга JSON: {e}. Сырой ответ: {text[:500]}")
                
        elif status == 409:
            print("WAF выдал капчу. Обрабатываем картинку...")
            res_json = json.loads(text)
            img_tag = res_json["payload"]["captcha"]
            base64_data = re.search(r'data:image/jpeg;base64,(.*?)"', img_tag).group(1)
            with open("captcha.jpg", "wb") as fh:
                fh.write(base64.b64decode(base64_data))
            
            os.system("start captcha.jpg")
            print("\n👉 Введи капчу в окне Chrome или в консоль.")
            input("После ввода капчи нажми Enter здесь...")
        else:
            print(f"Статус ответа: {status}. Мегафон всё ещё упирается.")
            print("Попробуй прямо в окне Chrome кликнуть 'Подобрать' руками ещё раз.")
            input("Нажми Enter здесь после ручного клика...")

        # Не закрываем сам браузер, только отключаемся от него
        print("Скрипт завершил сессию отладки.")

if __name__ == "__main__":
    run()