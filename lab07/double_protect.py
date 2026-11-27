# ЛР7 Комплексний захист особистого файлу
# два етапи: 1) шифрування паролем (як у ЛР5)  2) приховування в картинці LSB (як у ЛР3)
# Малик Олексій, 6.04.122.010.23.1

import hashlib
import base64
import os
from PIL import Image

LEN_BITS = 32
password = "Malyk_23.12.2005"     # етап 1: пароль для шифрування
stego_word = "kharkiv_sunset"      # етап 2: секретне слово, з якого пікселя почати


# ---------- етап 1: шифрування (з ЛР5) ----------

def make_stream(key, salt, length):
    stream = b""
    block = 0
    while len(stream) < length:
        stream = stream + hashlib.sha256(key + salt + str(block).encode()).digest()
        block = block + 1
    return stream


def encrypt(data, pwd):
    key = hashlib.sha256(pwd.encode("utf-8")).digest()
    salt = os.urandom(8)
    stream = make_stream(key, salt, len(data))
    result = []
    for i in range(len(data)):
        result.append(data[i] ^ stream[i])
    return salt + bytes(result)


def decrypt(data, pwd):
    key = hashlib.sha256(pwd.encode("utf-8")).digest()
    salt = data[0:8]
    body = data[8:]
    stream = make_stream(key, salt, len(body))
    result = []
    for i in range(len(body)):
        result.append(body[i] ^ stream[i])
    return bytes(result)


# ---------- етап 2: стеганографія LSB (з ЛР3) ----------

def bytes_to_bits(data):
    bits = ""
    for b in data:
        bits = bits + format(b, "08b")
    return bits


def bits_to_bytes(bits):
    data = []
    for i in range(0, len(bits) - 7, 8):
        data.append(int(bits[i:i + 8], 2))
    return bytes(data)


# з якого пікселя почати, рахую з секретного слова
def start_pixel(word, total):
    h = hashlib.sha256(word.encode("utf-8")).hexdigest()
    return int(h, 16) % (total // 2)


def set_last_bit(value, bit):
    if value % 2 == 1:
        value = value - 1
    return value + int(bit)


def hide(data, in_path, out_path, word):
    img = Image.open(in_path).convert("RGB")
    pixels = img.load()
    w, h = img.size
    bits = format(len(data) * 8, "0" + str(LEN_BITS) + "b") + bytes_to_bits(data)
    start = start_pixel(word, w * h)
    print("  секретне слово -> починаю з пікселя", start)
    if start + len(bits) // 3 + 1 > w * h:
        print("Файл не влазить у картинку")
        return False
    k = 0
    p = start
    while k < len(bits):
        x = p % w
        y = p // w
        rgb = list(pixels[x, y])
        for c in range(3):
            if k < len(bits):
                rgb[c] = set_last_bit(rgb[c], bits[k])
                k = k + 1
        pixels[x, y] = (rgb[0], rgb[1], rgb[2])
        p = p + 1
    img.save(out_path, "PNG")
    return True


def read_bits(pixels, w, start, count):
    bits = ""
    p = start
    while len(bits) < count:
        x = p % w
        y = p // w
        for value in pixels[x, y]:
            if len(bits) < count:
                bits = bits + str(value % 2)
        p = p + 1
    return bits


def extract(path, word):
    img = Image.open(path).convert("RGB")
    pixels = img.load()
    w, h = img.size
    start = start_pixel(word, w * h)
    length = int(read_bits(pixels, w, start, LEN_BITS), 2)
    if length == 0 or length > (w * h - start) * 3 - LEN_BITS:
        return b""
    bits = read_bits(pixels, w, start, LEN_BITS + length)
    return bits_to_bytes(bits[LEN_BITS:])


def sha(data):
    return hashlib.sha256(data).hexdigest()


# ---------- повний захист і відновлення ----------

def protect(file_path, image_path, out_path, pwd, word):
    f = open(file_path, "rb")
    data = f.read()
    f.close()
    print("Файл:", file_path, len(data), "байт, SHA-256:", sha(data)[0:16] + "...")

    secret = encrypt(data, pwd)
    temp = file_path + ".enc"
    f = open(temp, "wb")
    f.write(secret)
    f.close()
    print("Етап 1: зашифровано паролем ->", temp)

    f = open(temp, "rb")
    secret = f.read()
    f.close()
    hide(secret, image_path, out_path, word)
    print("Етап 2: сховано в картинку ->", out_path)

    os.remove(temp)
    print("Тимчасовий файл", temp, "видалено")
    return sha(data)


def restore(image_path, out_path, pwd, word):
    secret = extract(image_path, word)
    if secret == b"":
        print("  Етап 2: у картинці нічого не знайдено")
        return None
    print("  Етап 2: витягнуто", len(secret), "байт")
    data = decrypt(secret, pwd)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        print("  Етап 1: неправильний пароль, вийшли незрозумілі байти:", data[0:12])
        return None
    f = open(out_path, "wb")
    f.write(data)
    f.close()
    print("  Етап 1: розшифровано ->", out_path)
    return data


print("=== ЛР7: подвійний захист файлу ===")
file_path = input("Файл (Enter = files/rezume.txt): ")
if file_path == "":
    file_path = "files/rezume.txt"

print()
print("--- Захист ---")
original_hash = protect(file_path, "images/cover.png", "images/photo_with_data.png", password, stego_word)

print()
print("--- Відновлення з правильним паролем і словом ---")
data = restore("images/photo_with_data.png", "files/rezume_restored.txt", password, stego_word)
if data is not None:
    print("  SHA-256 збігається з оригіналом:", sha(data) == original_hash)
    print("  Текст:", data.decode("utf-8").split("\n")[0], "...")

print()
print("--- Знаю пароль, але не знаю секретне слово ---")
restore("images/photo_with_data.png", "files/try1.txt", password, "kharkiv")

print()
print("--- Знаю секретне слово, але не знаю пароль ---")
restore("images/photo_with_data.png", "files/try2.txt", "qwerty", stego_word)

print()
print("--- Звичайна картинка без даних ---")
restore("images/cover.png", "files/try3.txt", password, stego_word)
