import requests
import json
from logger import log_error, log_info, log_api_error

class DeepSeekAPI:
    """Класс для работы с DeepSeek API"""
    
    def __init__(self, api_key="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"):
        self.api_key = api_key
        self.base_url = "https://api.deepseek.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def moderate_message(self, message):
        """
        Модерация сообщения через DeepSeek API
        Возвращает: (is_safe: bool, reason: str)
        """
        try:
            # Промпт для модерации
            moderation_prompt = f"""
            Проанализируй следующее сообщение на предмет нарушений:
            - Оскорбления и токсичность
            - Спам и реклама
            - Неприемлемый контент
            - Угрозы и агрессия
            
            Сообщение: "{message}"
            
            Ответь только "SAFE" если сообщение безопасно, или "UNSAFE: причина" если есть нарушения.
            """
            
            payload = {
                "model": "deepseek-chat",
                "messages": [
                    {
                        "role": "user",
                        "content": moderation_prompt
                    }
                ],
                "max_tokens": 100,
                "temperature": 0.1
            }
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content'].strip()
                
                if content.startswith("SAFE"):
                    log_info(f"Message moderation: SAFE - '{message[:50]}...'")
                    return True, "Сообщение безопасно"
                elif content.startswith("UNSAFE"):
                    reason = content.replace("UNSAFE:", "").strip()
                    log_info(f"Message moderation: UNSAFE - '{message[:50]}...' - Reason: {reason}")
                    return False, reason
                else:
                    log_info(f"Message moderation: SAFE (default) - '{message[:50]}...'")
                    return True, "Сообщение безопасно"
            else:
                log_api_error("DeepSeek", "chat/completions", f"HTTP {response.status_code}: {response.text}")
                # В случае ошибки API разрешаем сообщение
                return True, "Ошибка модерации, сообщение разрешено"
                
        except Exception as e:
            log_api_error("DeepSeek", "moderate_message", e)
            # В случае ошибки разрешаем сообщение
            return True, "Ошибка модерации, сообщение разрешено"
    
    def generate_response(self, message, context=""):
        """
        Генерация ответа через DeepSeek API
        """
        try:
            system_prompt = """
            Ты - дружелюбный помощник в приложении Масяня. 
            Отвечай кратко, позитивно и по-дружески.
            Используй эмодзи для выражения эмоций.
            """
            
            messages = [
                {"role": "system", "content": system_prompt}
            ]
            
            if context:
                messages.append({"role": "user", "content": f"Контекст: {context}"})
            
            messages.append({"role": "user", "content": message})
            
            payload = {
                "model": "deepseek-chat",
                "messages": messages,
                "max_tokens": 200,
                "temperature": 0.7
            }
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=15
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content'].strip()
                log_info(f"Generated response for: '{message[:30]}...'")
                return content
            else:
                log_api_error("DeepSeek", "chat/completions", f"HTTP {response.status_code}: {response.text}")
                return "Извините, не могу ответить прямо сейчас 😔"
                
        except Exception as e:
            log_api_error("DeepSeek", "generate_response", e)
            return "Произошла ошибка при генерации ответа 😔"
    
    def analyze_sentiment(self, message):
        """
        Анализ тональности сообщения
        Возвращает: (sentiment: str, confidence: float)
        """
        try:
            prompt = f"""
            Определи тональность сообщения: "{message}"
            
            Ответь в формате: ТОНАЛЬНОСТЬ:УВЕРЕННОСТЬ
            Где ТОНАЛЬНОСТЬ может быть: positive, negative, neutral
            А УВЕРЕННОСТЬ - число от 0.0 до 1.0
            
            Пример: positive:0.8
            """
            
            payload = {
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 50,
                "temperature": 0.1
            }
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content'].strip()
                
                if ":" in content:
                    sentiment, confidence = content.split(":")
                    return sentiment.strip(), float(confidence.strip())
                else:
                    return "neutral", 0.5
            else:
                log_api_error("DeepSeek", "analyze_sentiment", f"HTTP {response.status_code}")
                return "neutral", 0.5
                
        except Exception as e:
            log_api_error("DeepSeek", "analyze_sentiment", e)
            return "neutral", 0.5

# Глобальный экземпляр API
deepseek_api = DeepSeekAPI()