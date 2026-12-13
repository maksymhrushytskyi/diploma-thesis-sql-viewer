"""Voice input via SpeechRecognition + Google Web Speech API."""

from sql_viewer.config import VOICE_LANGUAGE, VOICE_TIMEOUT_SECONDS


class VoiceInputError(RuntimeError):
    pass


def recognize_speech(language: str = VOICE_LANGUAGE, timeout: int = VOICE_TIMEOUT_SECONDS) -> str:
    """Listen to the default microphone and return the recognised text."""
    try:
        import speech_recognition as sr
    except ImportError as error:
        raise VoiceInputError("Пакет SpeechRecognition не встановлено.") from error

    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source)
            audio = recognizer.listen(source, timeout=timeout)
        return recognizer.recognize_google(audio, language=language)
    except sr.WaitTimeoutError as error:
        raise VoiceInputError("Не почуто голосу, спробуйте ще раз.") from error
    except sr.UnknownValueError as error:
        raise VoiceInputError("Не розпізнано, спробуйте ще раз.") from error
    except sr.RequestError as error:
        raise VoiceInputError("Помилка сервісу розпізнавання.") from error
    except (OSError, AttributeError) as error:  # no microphone / PyAudio missing
        raise VoiceInputError(f"Мікрофон недоступний: {error}") from error
