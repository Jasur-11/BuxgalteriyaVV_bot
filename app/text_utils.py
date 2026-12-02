from html import escape


def esc(value) -> str:
    """Foydalanuvchi kiritgan matnni HTML ichida xavfsiz ko'rsatish uchun."""
    return escape(str(value), quote=False)


def esc_attr(value) -> str:
    """HTML atributi ichida ishlatish uchun (masalan href)."""
    return escape(str(value), quote=True)
