import os
import random
import sys
from math import atan2, cos, degrees, hypot, pi, radians, sin

import PyQt5
from PyQt5.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import (
    QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen,
    QPixmap, QPolygonF, QRadialGradient
)
from PyQt5.QtWidgets import QApplication, QWidget

# Chỉ cho Qt chỗ chứa plugin, tránh lỗi: Could not find the Qt platform plugin "windows"
PLUGIN = os.path.join(os.path.dirname(os.path.abspath(PyQt5.__file__)), "Qt5", "plugins")
if os.path.isdir(PLUGIN):
    os.environ["QT_PLUGIN_PATH"] = PLUGIN
    os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = os.path.join(PLUGIN, "platforms")

# ---- CHỈNH NHANH Ở ĐÂY ----
RONG, CAO = 1211, 908  # khung cảnh
DONG_NUOC = 1.0  # dòng nước làm cây đung đưa (0: đứng yên, 2: mạnh)
TOC_DO_CA = 1.0  # tốc độ cá bơi
SO_BOT = 45  # số bọt khí
MAT = 190  # độ cao mặt nước


# ---- HÀM VẼ PHỤ ----
random.seed(7)  # cây luôn mọc giống nhau
ng, nn, gs, chon = random.uniform, random.random, random.gauss, random.choice


def mau(ma, alpha=255):
    c = QColor(ma)
    c.setAlpha(int(max(0, min(255, alpha))))
    return c


def pha_mau(a, b, k):
    """Pha màu a với b, k từ 0 đến 1."""
    a, b, k = QColor(a), QColor(b), max(0, min(1, k))
    return QColor(*(int(m + (n - m) * k) for m, n in zip(a.getRgb()[:3], b.getRgb()[:3])))


def dai_mau(x1, y1, x2, y2, *moc):
    g = QLinearGradient(x1, y1, x2, y2)
    for k, m in moc:
        g.setColorAt(k, QColor(m))
    return g


def to(p, m):
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(QColor(m) if isinstance(m, str) else m))


def but(p, m, day):
    p.setPen(QPen(QColor(m), day, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)


def tron(p, x, y, rx, ry=None):
    p.drawEllipse(QPointF(x, y), rx, rx if ry is None else ry)


def ke(p, x1, y1, x2, y2):
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def da_giac(p, *diem):
    p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in diem]))


def duong(x, y, *doan):
    """Mỗi đoạn có 2 số (thẳng), 4 hoặc 6 số (cong)."""
    path = QPainterPath(QPointF(x, y))
    for d in doan:
        (path.lineTo if len(d) == 2 else path.quadTo if len(d) == 4 else path.cubicTo)(*d)
    return path


def net(p, *diem):
    p.drawPath(duong(*diem))


def hop(p, x, y, w, h, r=0):
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def mem(p, x, y, rx, ry, m, a):
    """Vệt màu mềm tan dần ra ngoài."""
    g = QRadialGradient(QPointF(0, 0), 1)
    for k, h in ((0, 1), (.5, .6), (.8, .18), (1, 0)):
        g.setColorAt(k, mau(m, a * h))
    p.save()
    p.translate(x, y)
    p.scale(rx, ry)
    to(p, g)
    p.drawEllipse(QPointF(0, 0), 1, 1)
    p.restore()


def huong(g):
    return sin(radians(g)), -cos(radians(g))


def la(p, x, y, goc, dai, rong, m, uon=.0, gan=0):
    """Một chiếc lá: goc 0 hướng lên, uon là độ cong, gan là số gân."""
    s, h = huong(goc)
    nx, ny = -h, s
    tx, ty = x + s * dai, y + h * dai
    gx, gy = x + s * dai * .5 - nx * uon * dai, y + h * dai * .5 - ny * uon * dai
    c = QColor(m)
    to(p, dai_mau(x, y, tx, ty, (0, c.darker(170)), (.55, c), (1, c.lighter(125))) if rong > 2.2 else c)
    net(p, x, y, (gx + nx * rong, gy + ny * rong, tx, ty), (gx - nx * rong, gy - ny * rong, x, y))
    if rong > 2.2:  # nửa lá sáng
        to(p, mau(c.lighter(135), 120))
        net(p, x, y, (gx - nx * rong, gy - ny * rong, tx, ty), (gx, gy, x, y))
        but(p, mau(c.lighter(165), 150), .5 + rong * .02)  # gân giữa
        net(p, x, y, (gx, gy, tx, ty))
    if gan:
        for i in range(gan):
            k = (i / (gan - 1) - .5) * 1.3 if gan > 1 else 0
            but(p, mau(c.darker(165), 150), .9)
            net(p, x, y, (gx + nx * rong * k, gy + ny * rong * k, tx, ty))
        for i in range(3, int(dai / 7)):  # gân ngang
            k = i * 7 / dai
            q, r = 2 * k * (1 - k), rong * 1.7 * k * (1 - k)
            a, b = x + (tx - x) * k * k + (gx - x) * q, y + (ty - y) * k * k + (gy - y) * q
            for z in (-r, r):
                ke(p, a, b, a + nx * z + s * r * .5, b + ny * z + h * r * .5)


# ---- CÁC LOẠI CÂY THỦY SINH ----
def cay_kim(p, x1, y1, x2, y2, dai, toi, sang, buoc=5, day=1.0):
    """Rong đuôi chó: lá kim mọc quanh thân."""
    n = int(hypot(x2 - x1, y2 - y1) / buoc)
    cg = ng(-14, 14)
    for i in range(n + 1):
        k = i / n
        x, y = x1 + (x2 - x1) * k + cg * sin(k * pi), y1 + (y2 - y1) * k
        d = dai * (.75 + .35 * sin(k * pi)) * (1 if k < .88 else 1.25 - (k - .88) * 5)
        for g in (-72, -48, -22, 22, 48, 72):
            g += ng(-9, 9) - k * .2 * g
            la(p, x, y, g, d * ng(.8, 1.1), day, pha_mau(toi, sang, nn() * .6 + k * .4),
               .16 if g < 0 else -.16)


def cay_la_nho(p, x, y, cao, goc, co, toi, sang):
    """Thân đứng, lá nhỏ mọc từng cặp."""
    n = max(3, int(cao / (co * .75)))
    s, c = sin(radians(goc)), cos(radians(goc))
    but(p, mau(toi, 200), 1.1)
    ke(p, x, y, x + s * cao, y - c * cao)
    for i in range(n + 1):
        k = i / n
        m = pha_mau(toi, sang, k * .75 + nn() * .25)
        for g in (-65, 65, -28, 28):
            la(p, x + s * cao * k, y - c * cao * k, goc + g + ng(-18, 18),
               co * ng(.75, 1.15), co * .3, m)


def bui_co(p, x1, x2, y1, y2, n, dai, rong, toi, sang, xoe=50, uon=.2):
    """Bụi lá dài xòe từ gốc."""
    for i in range(n):
        k = i / n
        g = gs(0, xoe * .6)
        la(p, ng(x1, x2), y1 + (y2 - y1) * k + ng(-8, 8), g, dai * ng(.6, 1.15),
           rong * ng(.7, 1.2), pha_mau(toi, sang, nn() * .65 + k * .35),
           uon * (-1 if g > 0 else 1) * ng(.3, 1.2))


def duong_xi_nuoc(p):  # búi lá dài rối trên cao bên trái
    for x, y, rx, ry in ((140, 330, 150, 120), (70, 400, 90, 100), (230, 300, 90, 70)):
        mem(p, x, y, rx, ry, "#04260c", 235)
    for i in range(400):
        k = i / 400
        x, y = 145 + gs(0, 58), 325 + gs(0, 48)
        g = chon((-1, 1)) * ng(45, 178)
        la(p, x, y, g, ng(45, 125), ng(3, 8),
           pha_mau("#062c0c", "#358f1e", nn() * .55 + k * .45), ng(-.45, .45))


def reu_cau(p):  # búi rêu tối màu treo giữa bể
    mem(p, 455, 368, 88, 78, "#03170c", 255)
    for i in range(2600):
        g, r = ng(0, 360), 62 * nn() ** .5 * (1 + .16 * sin(i % 7))
        x, y = 455 + r * sin(radians(g)) * 1.1, 368 - r * cos(radians(g))
        la(p, x, y, ng(-90, 90), ng(5, 12), 1.4, pha_mau("#03170c", "#2f7038", nn() ** 2 * (1.2 - (y - 300) / 150)))


def cay_kiem(p):  # cây lá to có gân
    for x, y, g, d, r, u, s in ((345, 590, -28, 200, 26, .1, .1), (330, 580, -50, 130, 22, .1, .0),
            (375, 600, 20, 225, 25, .05, .15), (350, 600, -8, 290, 27, .06, .3),
            (330, 560, -14, 170, 24, .1, .35), (385, 605, 36, 285, 34, -.05, .4),
            (362, 600, 4, 215, 36, -.03, .6), (385, 590, 15, 218, 36, -.05, .75),
            (345, 600, -16, 175, 30, .06, .85), (425, 610, 48, 110, 14, .1, .8)):
        la(p, x, y, g, d, r, pha_mau("#0f6418", "#45bd1e", s), u, 5)


def co_dai(p):  # vài sợi cỏ dài giữa bể
    mem(p, 560, 600, 100, 90, "#07401a", 220)
    for i in range(34):
        la(p, ng(490, 625), 645, ng(-9, 9), ng(110, 300), ng(5, 8), pha_mau("#0d5a1c", "#4cb82e", nn()), ng(-.06, .06))


def rong_giua(p):
    mem(p, 670, 510, 120, 150, "#0b5a1c", 220)
    ds = [(ng(575, 785), ng(560, 660)) for _ in range(32)]
    for i, (x, y) in enumerate(ds):
        cao = ng(150, 290) - abs(x - 660) * .5
        cay_kim(p, x, y, x + (x - 670) * .35 + ng(-25, 15), y - cao, 24,
                pha_mau("#0c5a16", "#2a8a1c", i / 32), pha_mau("#2f8f1e", "#7bd634", i / 32), 6)
    cay_kim(p, 640, 480, 535, 312, 26, "#1f8a22", "#6fdc3a", 6)


def rong_vang(p):  # hai ngọn rong vàng xanh bên trái
    for x1, y1, x2, y2, d in ((182, 690, 207, 462, 19), (292, 640, 283, 408, 20), (215, 740, 216, 630, 14)):
        cay_kim(p, x1, y1, x2, y2, d, "#4f8a14", "#c4dc4a", 4.5, 1.1)


def rung_sau(p):  # rong lá mảnh phía sau
    for x, y, rx, ry in ((1010, 340, 240, 170), (1130, 420, 160, 190), (860, 440, 130, 130), (1000, 520, 260, 130)):
        mem(p, x, y, rx, ry, "#064018", 235)
    for i in range(100):
        x, k = ng(770, 1200), i / 100
        y1, cao = 540, ng(170, 325) - max(0, 900 - x) * .7
        lech = ng(-50, 35)
        but(p, mau(pha_mau("#0c5a1c", "#4aa82a", k), 190), 1.1)
        net(p, x, y1, (x + lech * .1, y1 - cao * .6, x + lech, y1 - cao))
        for j in range(int(cao / 11)):
            q = j * 11 / cao
            for s in (-1, 1):
                la(p, x + lech * q * q, y1 - cao * q, s * ng(25, 80), ng(16, 32), 1.5,
                   pha_mau("#0e5f1e", "#6cc53a", nn() * .6 + k * .4), -.1 * s)


def bui_giua(p):  # bụi lá nhỏ xanh sáng
    mem(p, 925, 500, 170, 80, "#0a5214", 235)
    mem(p, 1130, 540, 110, 60, "#0a5214", 235)
    for i in range(160):
        x = ng(800, 1062) if i % 3 else ng(1040, 1200)
        dinh = 405 + 45 * abs(sin(x * .028)) if x < 1062 else 500
        y = dinh + 45 + (i / 160) * 95
        cay_la_nho(p, x, y, ng(35, 62), ng(-12, 28), 11,
                pha_mau("#13701a", "#2c9a1a", i / 160), pha_mau("#3fae1f", "#8df02f", nn()))


def la_dai_phai(p):  # lớp lá dài sẫm bên phải
    for x, y, rx, ry in ((760, 610, 130, 90), (950, 640, 210, 110), (1120, 660, 130, 110)):
        mem(p, x, y, rx, ry, "#03280c", 250)
    bui_co(p, 670, 1200, 590, 735, 420, 100, 8, "#0a4a14", "#35a826", 62, .18)


def tham_trai(p):  # thảm cây lá tươi bên trái
    mem(p, 140, 740, 215, 150, "#0b5a10", 255)
    for i in range(360):
        k = i / 360
        x, y = ng(2, 320), 640 + 205 * k
        x += (x > 200) * (gs(0, 14) - max(0, k - .7) * 170)
        khoi = .5 + .5 * sin(x * .045 + 2 * sin(y * .03))
        for g in (-78, -48, -18, 14, 44, 76):
            la(p, x, y, g + ng(-14, 14), ng(26, 44), ng(4, 6.5),
               pha_mau("#0c5a10", "#86f03a", nn() * .55 + .45 * khoi), ng(-.15, .15))


def duong_xi_xanh(p):  # dương xỉ xanh đậm, lá xẻ
    mem(p, 420, 670, 130, 115, "#052a16", 255)
    for i in range(150):
        k = i / 150
        x, y, g = 420 + gs(0, 54), 700 + ng(-60, 45), ng(-85, 85)
        dai, m = ng(45, 88), pha_mau("#0a3a22", "#45b85e", nn() * .6 + k * .4)
        s, c = huong(g)
        for j in range(11):
            q = j / 10
            for b in (-1, 1):
                la(p, x + s * dai * q, y + c * dai * q + 14 * q * q, g + b * 52, 17 * (1.1 - q), 3.2, m, .12 * b)


def bui_non(p):  # bụi tròn xanh nõn phía trước
    mem(p, 812, 725, 135, 118, "#1f7d0c", 255)
    for i in range(330):
        k = i / 330
        y = 648 + 162 * k
        w = 118 * (1 - abs((y - 738) / 112) ** 2.2) ** .5
        cay_la_nho(p, 810 + ng(-w, w), y, ng(15, 30), ng(-25, 25), 8.5,
                pha_mau("#1c7a0c", "#3fa812", nn()), pha_mau("#4fb814", "#b8ff48", nn()))


def co_phai(p):  # cỏ thấp bên phải bò ra nền
    mem(p, 1010, 720, 190, 70, "#04300e", 240)
    bui_co(p, 890, 1080, 700, 808, 270, 54, 4.2, "#1c7a26", "#7be25c", 85, .25)
    bui_co(p, 1050, 1200, 690, 756, 150, 48, 3.8, "#135f1e", "#58c048", 85, .25)


def ray_la_tron(p):  # cây ráy lá tròn
    mem(p, 350, 770, 85, 60, "#041f0e", 255)
    mem(p, 365, 805, 60, 24, "#4a1512", 255)
    for x in (215, 300, 345, 440, 560, 645, 685):  # khóm cỏ nhỏ mọc trên cát
        bui_co(p, x - 12, x + 12, 805, 838, 26, 38, 3.4, "#1f7a1e", "#8be84a", 60)
    for i in range(66):
        x, y = 350 + gs(0, 34), 762 + gs(0, 24)
        la(p, x, y, ng(-115, 115), ng(24, 36), 13, pha_mau("#0b4a20", "#37a53c", nn() * .5 + i / 132), .05, 1)


def rung_trai(p):  # rong cao phía sau bên trái
    for i in range(34):
        x = ng(225, 615)
        cay_kim(p, x, 630, x + ng(-25, 25), ng(285, 430), 27, "#0a4a1c", pha_mau("#2a8a30", "#58b848", nn()), 7)


def cay_do(p):  # cụm cây lá đỏ
    for i in range(38):
        cay_la_nho(p, 610 + gs(0, 24), 650 + i, ng(70, 125), ng(-14, 14), 17, "#5a1018", pha_mau("#c02a2a", "#ff8a5a", nn()))


# (hàm vẽ, vùng x, y, rộng, cao, gốc y, độ lay)
CAY_SAU = [(rung_trai, 180, 240, 480, 400, 630, .03), (duong_xi_nuoc, 0, 190, 430, 340, 250, .01), (reu_cau, 350, 275, 210, 190, 300, .006),
        (rung_sau, 730, 190, 481, 460, 600, .03), (co_dai, 480, 320, 160, 320, 630, .035),
        (cay_kiem, 210, 290, 360, 330, 610, .022), (rong_giua, 480, 280, 390, 400, 660, .034)]
CAY_GIUA = [(cay_do, 500, 480, 220, 220, 700, .025), (bui_giua, 750, 370, 461, 260, 620, .028), (la_dai_phai, 580, 480, 631, 300, 740, .028),
        (rong_vang, 140, 380, 200, 370, 740, .028)]
CAY_TRUOC = [(tham_trai, 0, 580, 400, 300, 850, .03), (duong_xi_xanh, 230, 540, 400, 270, 770, .022),
        (ray_la_tron, 180, 680, 540, 170, 810, .012), (co_phai, 830, 630, 381, 210, 800, .036),
        (bui_non, 660, 590, 310, 250, 820, .022)]

# ---- CÁ ----
# loài: (nửa bề cao, màu đầu, màu thân, màu gốc đuôi, màu vây, vây đuôi dài, vây lưng cao)
LOAI_CA = {
    "vang": (.25, "#ff7a08", "#ffb02a", "#ff9a14", "#ffd45a", .3, .13),
    "tim": (.23, "#ff7a0c", "#b3a8ff", "#ffc248", "#d8f2e0", .36, .14),
    "hong": (.25, "#ffb3ad", "#ffe3e6", "#ffd9e2", "#ffeef4", .36, .13),
    "do": (.2, "#ff3a1e", "#e8141a", "#ff2a18", "#ff5a48", .26, .12),
    "trang": (.17, "#ffcdb8", "#f4f0ec", "#cfeaf6", "#8fdcff", .36, .12),
    "bac": (.14, "#8fa8ae", "#b9ced2", "#6f8a90", "#a9c4c8", .28, .12),
    "mui_do": (.14, "#ff0a22", "#b7d0c4", "#a9c6bc", "#dff0ea", .28, .11),
    "than_tien": (.3, "#a89c80", "#3a3630", "#1c1a1c", "#23222a", .26, .0)}
# (loài, x, y, dài, hướng bơi, lớp); lớp 0 ở sau, 2 ở trước
DAN_CA = [("tim", 305, 410, 104, 1, 1), ("vang", 558, 398, 74, -1, 1), ("vang", 554, 438, 48, -1, 0),
        ("tim", 488, 556, 106, -1, 2), ("vang", 776, 352, 80, -1, 1), ("vang", 856, 507, 60, -1, 2),
        ("vang", 28, 647, 48, -1, 2), ("vang", 104, 650, 48, -1, 2), ("vang", 556, 588, 42, 1, 1),
        ("vang", 722, 315, 36, -1, 0), ("hong", 94, 474, 90, -1, 2), ("trang", 642, 552, 108, -1, 2),
        ("do", 107, 210, 34, 1, 1), ("do", 396, 276, 30, 1, 1), ("do", 890, 207, 42, 1, 1),
        ("do", 878, 240, 54, -1, 1), ("do", 930, 236, 38, -1, 1), ("do", 980, 231, 42, -1, 1),
        ("vang", 690, 222, 42, 1, 0), ("trang", 832, 224, 60, -1, 1), ("hong", 716, 216, 46, 1, 0),
        ("hong", 754, 217, 46, -1, 0), ("hong", 632, 385, 52, 1, 1), ("than_tien", 905, 382, 86, 1, 1),
        ("than_tien", 785, 490, 88, 1, 1), ("bac", 616, 270, 74, 1, 1), ("bac", 958, 516, 86, -1, 2),
        ("bac", 944, 556, 66, -1, 2), ("bac", 565, 298, 46, 1, 0), ("bac", 212, 298, 84, -1, 1),
        ("mui_do", 870, 663, 68, 1, 2), ("mui_do", 1130, 668, 52, 1, 2), ("mui_do", 692, 343, 48, -1, 1),
        ("mui_do", 670, 462, 32, -1, 1), ("bac", 1077, 603, 50, 1, 2), ("bac", 396, 545, 42, 1, 1)]


def ve_ca(p, loai, quay):
    """Cá dài 1 đơn vị, đầu bên phải; quay là nhịp vẫy đuôi."""
    h, dau, than, duoi, vay, dv, lung = LOAI_CA[loai]
    tt = loai == "than_tien"

    def ve_vay(m, a, *doan):
        to(p, mau(m, a))
        net(p, *doan)

    # Vây đuôi co giãn theo nhịp vẫy, có tia vây
    d, w = dv * (.86 + .14 * quay), (h * .8 + .05) * (1 + .06 * quay)
    ve_vay(vay, 165, -.2, -.035, (-.3, -w * .5, -.2 - d, -w), (-.13 - d, 0, -.2 - d, w), (-.3, w * .5, -.2, .035))
    but(p, mau("#fff", 26 if tt else 95), .007)
    for i in range(-3, 4):
        ke(p, -.22, i * .008, -.17 - d, i * w * .26)
    if tt:  # vây cao
        ve_vay(vay, 240, .12, -.24, (-.12, -.42, -.2, -.74 - .02 * quay), (-.16, -.36, -.2, -.08))
        ve_vay(vay, 240, .08, .24, (-.08, .42, -.24, .7 + .02 * quay), (-.14, .34, -.2, .08))
        ve_vay("#8fd8ea", 130, -.13, .22, (-.14, .36, -.24, .62), (-.24, .3, -.19, .12))
        but(p, mau("#d8d4c4", 210), .018)
        net(p, .18, .22, (.16, .42, .06 + .03 * quay, .62))
    else:
        ve_vay(vay, 175, .2, -h * .72, (.02, -h - lung * 1.3, -.22, -h * .6 - lung), (-.16, -h * .4, -.16, -h * .35))
        ve_vay(vay, 165, .02, h * .8, (-.08, h + lung * .8, -.24, h * .7 + lung * .8), (-.16, h * .4, -.16, h * .35))
        ve_vay(vay, 175, .16, h * .8, (.1, h + lung * .5, .0, h + lung * .75), (.02, h * .9, .06, h * .85))
    # Thân
    hinh = duong(.5, .01, (.4, -h * .95, .02, -h * 1.35, -.22, -.045), (-.25, 0, -.22, .045),
            (.02, h * 1.35, .4, h * .95, .5, .01))
    k = .84 if loai == "mui_do" else .62
    to(p, dai_mau(-.24, 0, .5, 0, (0, duoi), (.38, than), (k, than), (min(1, k + .18), dau), (1, dau)))
    p.drawPath(hinh)
    p.save()
    p.setClipPath(hinh)
    if tt:
        for x, r in ((.27, .03), (.13, .045), (-.02, .05), (-.15, .03)):
            to(p, mau("#0c0b10", 215))
            tron(p, x, 0, r, .4)
        for i in range(24):
            to(p, mau("#c9b98c", 105))
            tron(p, .32 - i * .021, h * .75 * sin(i * 2.4), .022, .016)
    p.restore()
    if loai in ("bac", "mui_do"):  # sọc bên hông
        but(p, mau("#26383c" if loai == "bac" else "#dffcff", 130), .018)
        ke(p, -.2, 0, .3, -.01)
    to(p, dai_mau(0, -h, 0, h, (0, mau("#2a2010", 80)), (.35, mau("#fff", 35)), (.6, mau("#fff", 0)),
            (1, mau("#fff", 40 if tt else 80))))
    p.drawPath(hinh)
    # Mang, mắt
    but(p, mau("#7a3a20", 70), .012)
    net(p, .25, -h * .5, (.18, 0, .25, h * .55))
    ve_vay("#fff", 105, .19, .03, (.1, .0, .05, .05 + .05 * quay), (.08, .12, .19, .06))
    r = .042 if h > .16 else .032
    to(p, "#e8583a" if loai in ("hong", "vang", "tim") else "#e9e4d0")
    tron(p, .36, -h * .16, r * 1.25)
    to(p, "#0a0a10")
    tron(p, .36, -h * .16, r)
    to(p, "#fff")
    tron(p, .372, -h * .16 - r * .4, r * .32)


class Ca:
    def __init__(self, loai, x, y, dai, huong, lop):
        self.loai, self.x, self.y, self.dai, self.lop = loai, x, y, dai, lop
        self.huong = self.quay = huong
        self.vx, self.vy, self.nhip = huong * 6, 0, ng(0, 6)
        self.dich, self.han = (x + huong * 70, y), ng(3, 8)

    def boi(self, dt, moi):
        self.han -= dt
        gan = min(moi, key=lambda m: hypot(m[0] - self.x, m[1] - self.y), default=None)
        if gan:
            self.dich, nhanh = (gan[0], gan[1]), 95
        else:
            nhanh = 16 + self.dai * .12
            if self.han < 0 or hypot(self.dich[0] - self.x, self.dich[1] - self.y) < 14:
                tren = 212 if self.dai < 60 else 285
                self.dich = (max(50, min(1150, self.x + ng(-330, 330))),
                        max(tren, min(500 if self.lop == 0 else 650, self.y + ng(-70, 70))))
                self.han = ng(5, 14)
        dx, dy = self.dich[0] - self.x, self.dich[1] - self.y
        d, k = hypot(dx, dy) or 1, min(1, dt * 1.6)
        self.vx += (dx / d * nhanh * TOC_DO_CA - self.vx) * k
        self.vy += (dy / d * nhanh * TOC_DO_CA * .7 - self.vy) * k
        self.x += self.vx * dt
        self.y += self.vy * dt
        if abs(self.vx) > 4:
            self.huong = 1 if self.vx > 0 else -1
        self.quay += (self.huong - self.quay) * min(1, dt * 5)
        self.nhip += dt * (4 + hypot(self.vx, self.vy) * .13)

    def ve(self, p):
        q = self.quay
        p.save()
        p.translate(self.x, self.y + 1.5 * sin(self.nhip * .3))
        p.scale((1 if q >= 0 else -1) * max(.22, abs(q)), 1)
        p.rotate(max(-28, min(28, degrees(atan2(self.vy, abs(self.vx) + 14)))) + 1.5 * sin(self.nhip))
        p.scale(self.dai, self.dai)
        ve_ca(p, self.loai, sin(self.nhip))
        p.restore()


# ---- ĐÈN, KÍNH, ĐỒ TRANG TRÍ (vẽ một lần) ----
def ve_nen(p):
    # Tường, khung treo và đèn
    to(p, dai_mau(0, 0, RONG, 0, (0, "#54565a"), (.5, "#6a6b70"), (.94, "#4c4c50"), (.945, "#15161a"), (1, "#101114")))
    hop(p, 0, 0, RONG, 200)
    to(p, "#0e1013")
    for x, y, w, h in ((88, 12, 26, 172), (176, 96, 15, 90), (88, 20, 216, 18), (900, 32, 190, 18), (1064, 27, 27, 125),
            (190, 94, 140, 9), (870, 98, 130, 9), (983, 100, 14, 88)):
        hop(p, x, y, w, h)
    da_giac(p, (112, 38), (134, 38), (204, 100), (176, 100))
    da_giac(p, (1064, 50), (1042, 50), (972, 104), (998, 104))
    but(p, "#0b0c0e", 6)
    net(p, 870, 80, (950, 40, 1020, 70), (1060, 100, 1048, 160))
    to(p, dai_mau(0, 48, 0, 106, (0, "#53768c"), (1, "#a9d4e6")))
    da_giac(p, (298, 48), (896, 54), (856, 106), (334, 106))
    for x, l in ((356, 1), (446, .5), (533, .1), (618, -.2), (700, -.6), (782, -1.1)):
        mem(p, x + 26, 78, 62, 46, "#e8fbff", 170)
        to(p, "#fff")
        da_giac(p, (x + 8 * l, 51), (x + 42 + 8 * l, 51), (x + 40 + 24 * l, 104), (x - 2 + 24 * l, 104))
    to(p, dai_mau(0, 12, 0, 54, (0, "#26292e"), (.3, "#0d0f12"), (1, "#050608")))
    da_giac(p, (288, 14), (908, 24), (906, 54), (292, 48))
    # Tấm nền xanh
    to(p, dai_mau(0, 108, 0, 190, (0, "#1c5ea0"), (.5, "#1b4f98"), (1, "#2a7cc0")))
    hop(p, 198, 108, 786, 82)
    # Nước
    to(p, dai_mau(0, MAT, 0, 760, (0, "#0b6a58"), (.09, "#0f8f8c"), (.17, "#12c4e6"), (.24, "#10a6b8"),
            (.42, "#158a80"), (.66, "#14604c"), (1, "#041a10")))
    hop(p, 0, MAT, RONG, CAO - MAT)
    mem(p, 560, 292, 360, 26, "#3fe6ff", 230)
    mem(p, 440, 270, 260, 20, "#2ad2ff", 180)
    # Bóng cây soi ngược dưới mặt nước
    for x, rx, m in ((90, 130, "#0a4a18"), (440, 60, "#062a18"), (690, 120, "#1f7a30"), (980, 230, "#1d7a28")):
        mem(p, x, 212, rx, 34, m, 225)
    for _ in range(420):
        x = chon((ng(0, 330), ng(620, 1200), ng(1000, 1200)))
        la(p, x, ng(194, 236), ng(60, 120) * chon((-1, 1)), ng(14, 42), 2,
           mau(pha_mau("#0c5a1c", "#7fd24a", nn()), 150), ng(-.3, .3))


def ve_do_vat(p):
    # Hai ống thủy tinh sau rong
    for x, w in ((142, 40), (200, 34)):
        to(p, dai_mau(x, 0, x + w, 0, (0, mau("#1fae5a", 150)), (.4, mau("#0c6a3c", 90)), (1, mau("#2fd67a", 150))))
        hop(p, x + 5, 420, w - 10, 118)
        to(p, dai_mau(x, 0, x + w, 0, (0, mau("#9ab8b0", 150)), (.4, mau("#24483e", 130)), (1, mau("#8aa8a0", 150))))
        hop(p, x, 538, w, 110)
        to(p, "#6fe8b0")
        tron(p, x + w / 2, 537, w / 2, 5)
    # Nền cát vàng
    nen = duong(-5, 850, (150, 850, 250, 838), (380, 730, 560, 742), (700, 770, 800, 800), (1000, 790, 1215, 728),
            (1215, 915), (-5, 915))
    to(p, dai_mau(0, 730, 0, CAO, (0, "#b98a3c"), (.4, "#e6bf6a"), (.7, "#f0cd7c"), (1, "#c99a48")))
    p.drawPath(nen)
    p.save()
    p.setClipPath(nen)
    for i in range(70):
        x, y = ng(0, RONG), ng(745, 905)
        mem(p, x, y, ng(50, 130), ng(3, 7), chon(("#fff0b8", "#a87428")), 95)
    for i in range(15000):
        y = ng(725, 910)
        r = ng(.5, .9) + (y - 725) * .004
        to(p, mau(chon(("#fff3c4", "#f8dc92", "#d9a850", "#a8732c", "#8a5c24", "#fffdf0")), 125))
        tron(p, ng(0, RONG), y, r * 1.2, r)
    p.restore()
    # Hang phủ rêu
    mem(p, 605, 690, 125, 95, "#0a1a08", 255)
    mem(p, 540, 690, 52, 60, "#020503", 255)
    for i in range(3400):
        g = ng(-1.4, 1.5)
        r = nn() ** .5
        x, y = 612 + 98 * r * sin(g), 745 - 125 * r * cos(g)
        if x < 596 and y > 650 + (x - 510) * .35:
            continue
        la(p, x, y, degrees(g) + ng(-60, 60), ng(8, 18), 1.5,
           pha_mau("#0f2a0a", "#7f9a2c", nn() ** 1.7 * (1.15 - (y - 620) / 170)))
    # Đá cuội: (x, y, rộng, cao, xoay, màu)
    for x, y, a, b, g, m in ((508, 740, 22, 16, 0, "#4c4f50"), (562, 748, 34, 23, -12, "#585c5c"), (584, 766, 19, 13, -48, "#a0452f"),
            (508, 780, 23, 13, -4, "#e8a87c"), (607, 781, 25, 16, 6, "#dfe6ea"), (483, 803, 25, 16, 22, "#e4ecf2"),
            (651, 789, 27, 15, -22, "#d8cc98"), (455, 815, 26, 21, 20, "#7a5c44"), (523, 815, 24, 19, 14, "#e09a68"),
            (585, 813, 24, 10, -4, "#dfe8ee"), (390, 830, 20, 19, 12, "#cfc6a4"), (412, 820, 25, 19, 10, "#d8d2b4"),
            (341, 836, 30, 14, 8, "#d5dcd4"), (270, 844, 30, 17, -28, "#9fb596")):
        mem(p, x + 2, y + b * .75, a * 1.35, b * .8, "#4a2c08", 200)
        p.save()
        p.translate(x, y)
        p.rotate(g)
        c = QColor(m)
        to(p, dai_mau(0, -b, 0, b, (0, c.lighter(125)), (.45, c), (1, c.darker(230))))
        tron(p, 0, 0, a, b)
        mem(p, -a * .2, -b * .45, a * .6, b * .35, "#fff", 130)
        p.restore()


def ve_kinh(p):
    # Ống inox và cốc lọc bên trái
    for x, y1, y2, r, h in ((8, 205, 585, 22, -20), (55, 150, 585, 6, 20)):
        for m, d in (("#22302f", 9.5), ("#8b9a9c", 7), ("#eef6f6", 2)):
            but(p, m, d)
            net(p, x, y1, (x + r, y2 - 25), (x + r, y2 + 12, x + r + h, y2 + 12), (x + r + 2 * h, y2 + 10, x + r + 2 * h, y2 - 20))
    but(p, "#8b9a9c", 7)
    net(p, 42, 186, (38, 138, 56, 138), (76, 138, 75, 184))
    for x, w in ((-10, 34), (64, 73)):
        to(p, dai_mau(x, 0, x + w, 0, (0, "#4a5452"), (.2, "#dfe8e6"), (.4, "#4c5a58"), (.7, "#b8c6c4"), (1, "#2a3432")))
        hop(p, x, 538, w, 30)
        tron(p, x + w / 2, 568, w / 2, 5)
        to(p, "#c8d6d4")
        tron(p, x + w / 2, 538, w / 2, 5)
    # Máy lọc treo bên phải
    for x in (1107, 1192):
        for m, d in (("#4c6a72", 14), ("#a8c0c8", 10), ("#e8f6fa", 3)):
            but(p, m, d)
            net(p, x, 290, (x, 200), (x - 6, 128, x + 58, 128))
    to(p, dai_mau(1140, 0, 1204, 0, (0, "#8fa0b4"), (.4, "#dfe8f4"), (1, "#7f90a8")))
    hop(p, 1152, 296, 52, 200, 26)
    hop(p, 1136, 330, 36, 46, 12)
    hop(p, 1138, 428, 28, 48, 12)
    to(p, "#b8c6d8")
    tron(p, 1178, 348, 17, 25)
    but(p, "#71839a", 1.5)
    tron(p, 1178, 348, 10, 15)
    to(p, dai_mau(1085, 0, 1142, 0, (0, "#7f8fa4"), (.6, "#e4ecf8"), (1, "#a4b2c8")))
    hop(p, 1080, 299, 62, 198, 28)
    to(p, "#2c4a50")
    for y in range(374, 484, 8):
        hop(p, 1121, y, 19, 3.6, 1.6)
        hop(p, 1180, y - 4, 20, 3.4, 1.6)
    to(p, dai_mau(1068, 0, 1120, 0, (0, "#0fa8b8"), (.35, "#27dff0"), (.8, "#19c6da"), (1, "#0f8fa4")))
    hop(p, 1067, 300, 52, 197, 26)
    mem(p, 1090, 430, 17, 55, "#a8fcff", 150)
    # Mặt nước, cạnh kính
    to(p, mau("#a8e4f4", 26))
    hop(p, 0, 106, RONG, MAT - 106)
    for y1, y2, m, d in ((105, 107, "#6fc4cc", 2.4), (188, 188, "#d8fff8", 2.2), (191, 191, "#1c8f8a", 2.5)):
        but(p, m, d)
        ke(p, 0, y1, RONG, y2)
    for x1, y1, x2, y2 in ((0, 118, 130, 186), (0, 196, 185, 268), (1200, 206, 1050, 252), (1200, 118, 1110, 186)):
        but(p, mau("#7fe6e6", 120), 4)
        ke(p, x1, y1, x2, y2)
    for x, w in ((0, 8), (1198, 13)):
        to(p, dai_mau(x, 0, x + w, 0, (0, mau("#5fd0ee", 220)), (.5, mau("#1d86ac", 190)), (1, mau("#a8f0ff", 210))))
        hop(p, x, 108, w, CAO - 108)
    to(p, dai_mau(0, 840, 0, CAO, (0, mau("#5a3408", 0)), (1, mau("#5a3408", 110))))
    hop(p, 8, 840, 1190, 68)


# ---- BỂ CÁ ----
class BeCa(QWidget):
    def __init__(self, net=1.0):
        super().__init__()
        self.setWindowTitle("Bể kính thủy sinh")
        self.setMinimumSize(640, 480)
        self.net = net  # độ nét
        self.nen = self.lop(ve_nen, 0, 0, RONG, CAO)
        self.giua = self.lop(ve_do_vat, 0, 100, RONG, CAO - 100)
        self.kinh = self.lop(ve_kinh, 0, 0, RONG, CAO)
        self.cay = [[(self.lop(f, x, y, w, h), goc, lay, i * 1.7 + j) for j, (f, x, y, w, h, goc, lay) in enumerate(ds)]
                for i, ds in enumerate((CAY_SAU, CAY_GIUA, CAY_TRUOC))]
        self.ca = [Ca(*c) for c in DAN_CA]
        self.bot = [[ng(66, 134) if i % 3 else ng(1062, 1150), ng(MAT, 540),
                ng(.8, 2.6), ng(0, 6)] for i in range(SO_BOT)]
        self.gon = [(ng(20, 1190), nn() ** 1.6, ng(25, 120), ng(0, 6)) for _ in range(95)]
        self.moi, self.den, self.sang, self.t = [], True, 1.0, .0
        self.dong_ho = QElapsedTimer()
        self.dong_ho.start()
        self.hen = QTimer(self)
        self.hen.timeout.connect(self.nhip)
        self.hen.start(33)

    def lop(self, ham, x, y, w, h):
        """Vẽ sẵn một lớp cảnh ra ảnh cho nhẹ máy."""
        o = QPixmap(int(w * self.net), int(h * self.net))
        o.fill(Qt.transparent)
        p = QPainter(o)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.net, self.net)
        p.translate(-x, -y)
        ham(p)
        p.end()
        return o, QRectF(x, y, w, h)

    def nhip(self):
        dt = min(.08, self.dong_ho.restart() / 1000)
        self.t += dt
        self.sang += ((1 if self.den else 0) - self.sang) * min(1, dt * 3)
        for m in self.moi:  # thức ăn chìm dần
            m[1] += dt * 26
            m[0] += sin(self.t * 2 + m[2]) * .4
        for c in self.ca:
            c.boi(dt, self.moi)
            mx = c.x + c.huong * c.dai * .4
            self.moi = [m for m in self.moi if m[1] < 760 and hypot(m[0] - mx, m[1] - c.y) > 13
                    and hypot(m[0] - c.x, m[1] - c.y) > 10]
        for b in self.bot:
            b[1] -= dt * (24 + b[2] * 14)
            if b[1] < MAT + 4:
                b[1] = 540 if b[0] < 200 else 330
        self.update()

    def mousePressEvent(self, e):
        k, lx, ly = self.khung()
        pos = e.localPos()
        x, y = (pos.x() - lx) / k, (pos.y() - ly) / k
        if y < 108:
            self.den = not self.den  # bấm vào đèn: tắt hoặc bật
        elif 20 < x < 1190 and y < 740:  # bấm vào nước: thả thức ăn
            self.moi += [[x + ng(-28, 28), max(MAT + 6, y) + ng(-8, 8),
                    ng(0, 6)] for _ in range(7)]
            self.moi = self.moi[-60:]

    def khung(self):
        k = min(self.width() / RONG, self.height() / CAO)
        return k, (self.width() - RONG * k) / 2, (self.height() - CAO * k) / 2

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor("#1b1d20"))
        k, lx, ly = self.khung()
        p.translate(lx, ly)
        p.scale(k, k)
        p.setClipRect(QRectF(0, 0, RONG, CAO))
        self.dan(p, self.nen)
        self.ve_mat_nuoc(p, self.t)
        for i in range(3):
            if i == 1:
                self.dan(p, self.giua)
            for anh, goc, lay, pha in self.cay[i]:
                p.save()  # nghiêng quanh gốc cây
                p.translate(0, goc)
                p.shear(DONG_NUOC * lay * (sin(self.t * .8 + pha) + .4 * sin(self.t * 1.9 + pha * 2)), 0)
                p.translate(0, -goc)
                self.dan(p, anh)
                p.restore()
            for c in self.ca:
                if c.lop == i:
                    c.ve(p)
        for x, y, pha in self.moi:
            to(p, "#c8702a")
            tron(p, x, y, 2.6, 2)
        for x, y, r, pha in self.bot:
            x += 3 * sin(self.t * 2 + pha)
            to(p, mau("#d8fbff", 70))
            tron(p, x, y, r)
            but(p, mau("#fff", 170), .6)
            tron(p, x, y, r)
        self.ve_tia_sang(p, self.t)
        self.dan(p, self.kinh)
        if self.sang < .99:  # tắt đèn
            to(p, mau("#020a1c", 190 * (1 - self.sang)))
            hop(p, 0, 0, RONG, CAO)
            to(p, mau("#0a1420", 200 * (1 - self.sang)))
            da_giac(p, (298, 48), (896, 54), (856, 106), (334, 106))
        p.end()

    @staticmethod
    def dan(p, lop):
        p.drawPixmap(lop[1], lop[0], QRectF(lop[0].rect()))

    # Nước và ánh đèn chuyển động
    def ve_mat_nuoc(self, p, t):
        for x, k, w, pha in self.gon:
            a = .5 + .5 * sin(t * 1.1 + pha)
            y = MAT + 6 + k * 118 + 2 * sin(t * .9 + pha)
            but(p, mau("#c8fff6" if k > .45 else "#7ee8c0", 25 + 95 * a), .9 + 1.5 * k)
            x += 12 * sin(t * .5 + pha)
            net(p, x - w / 2, y, (x - w / 4, y - 5 * a, x, y), (x + w / 4, y + 5 * a, x + w / 2, y))

    def ve_tia_sang(self, p, t):
        for i, x in enumerate((250, 400, 560, 700, 850, 1000)):
            a = (15 + 9 * sin(t * .6 + i * 1.9)) * self.sang
            to(p, dai_mau(0, MAT, 0, 720, (0, mau("#d8fff0", a * .5)), (1, mau("#d8fff0", 0))))
            lech = (x - 610) * .35 + 14 * sin(t * .35 + i)
            for r in (.4, .6, .8, 1):
                da_giac(p, (x - 22 * r, MAT), (x + 22 * r, MAT), (x + 75 * r + lech, 720), (x - 75 * r + lech, 720))


if __name__ == "__main__":
    # PyQt5 không tự co giãn theo tỉ lệ màn hình (125%, 150%...) như PyQt6 nên phải bật ở đây
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    if hasattr(Qt, "HighDpiScaleFactorRoundingPolicy"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    man_hinh = app.primaryScreen()
    vung = man_hinh.availableGeometry()
    k = min(1.4, vung.width() * .95 / RONG, vung.height() * .9 / CAO)
    cua_so = BeCa(max(1.0, min(2.0, k * man_hinh.devicePixelRatio())))
    cua_so.resize(int(RONG * k), int(CAO * k))
    cua_so.show()
    sys.exit(app.exec_())
