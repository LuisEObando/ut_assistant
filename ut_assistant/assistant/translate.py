# assistant/translate.py
import os


USE_ARGOS = os.getenv("OFFLINE_TRANSLATION", "false").lower() == "true"
translator = None


if USE_ARGOS:
    try:
        import argostranslate.package, argostranslate.translate
        # instala paquete en->es si no existe
        installed = argostranslate.package.get_installed_packages()
        have = any(p.from_code == "en" and p.to_code == "es" for p in installed)
        if not have:
            # descarga el paquete oficial (~60-120MB); solo la primera vez
            pkg = next(p for p in argostranslate.package.get_available_packages() if p.from_code=="en" and p.to_code=="es")
            argostranslate.package.install_from_path(pkg.download())
        translator = argostranslate.translate
    except Exception:
        translator = None

def tr_en_es(text: str) -> str:
    if translator:
        try:
            return translator.translate(text, "en", "es")
        except Exception:
            pass
    return text
