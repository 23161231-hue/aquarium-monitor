# HỆ THỐNG GIÁM SÁT BỂ CÁ THỦY SINH
# File này cần file be_ca.py (bản PyQt5) nằm cùng thư mục. Chạy file này, không chạy be_ca.py.
import random
import sys
from math import pi, sin

from PyQt5.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QPainter, QPolygonF
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QWidget

try:
    import be_ca
    from be_ca import CAO, MAT, RONG, BeCa, but, dai_mau, hop, ke, mau, mem, net, to, tron
except ImportError:
    sys.exit("Không tìm thấy code bể cá: hãy lưu code bể cá với tên be_ca.py, cùng thư mục với file này.")

# ---------------- CHỈNH NHANH Ở ĐÂY ----------------
NHIET_TOT = (24.0, 28.0)       # khoảng tốt của nhiệt độ nước (°C)
PH_TOT = (6.5, 7.5)            # khoảng tốt của độ pH
TDS_TOT = (100, 300)           # khoảng tốt của TDS (ppm)
MUC_TOT = (85, 100)            # khoảng tốt của mực nước (%)
CHU_KY = 1000                  # bao nhiêu mili giây đọc cảm biến một lần
SO_MAU, SO_DU_DOAN = 60, 10    # số điểm trên biểu đồ và số điểm dự đoán

# Thông tin sinh viên hiện dưới tiêu đề
TRUONG = "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT"
KHOA = "KHOA ĐIỆN - ĐIỆN TỬ"
MON = "Môn: Cơ sở và ứng dụng IoT"
HO_TEN = "Họ và tên: Đỗ Quốc Bình"
MSSV = "MSSV: 23161231"


# ---------------- DỮ LIỆU ----------------
class HeThong:
    """Trạng thái 4 thiết bị và số đo 4 cảm biến."""

    def __init__(self):
        self.bat = {"den": True, "loc": True, "khi": True, "quat": True}
        self.do = {"nhiet": 26.8, "ph": 6.9, "tds": 190.0, "muc": 94.0}
        self.luu = {k: [] for k in self.do}
        for _ in range(SO_MAU):
            self.cap_nhat()

    def gui_lenh(self, ten, bat):
        """Bật/tắt thiết bị. Khi có mạch thật, gửi lệnh xuống ESP32 ở đây."""
        self.bat[ten] = bat

    def doc_cam_bien(self):
        """Số liệu GIẢ LẬP, thay đổi theo thiết bị. Khi có mạch thật, trả về số đo thật ở đây."""
        den, loc, khi, quat = (self.bat[k] for k in ("den", "loc", "khi", "quat"))
        dich = {"nhiet": (26.7 if den else 25.3) if quat else (29.2 if den else 22.8),
                "ph": (6.8 if den else 7.2) if khi else 7.8,
                "tds": 180 if loc else 360,
                "muc": 94}
        nhieu = {"nhiet": .07, "ph": .015, "tds": 2.2, "muc": .15}
        return {k: v + (dich[k] - v) * .03 + random.gauss(0, nhieu[k]) for k, v in self.do.items()}

    def cap_nhat(self):
        self.do = self.doc_cam_bien()
        for k, v in self.do.items():
            self.luu[k] = (self.luu[k] + [v])[-SO_MAU:]

    def du_doan(self):
        """Dự đoán tạm theo xu hướng gần nhất. Khi có mô hình LSTM, thay phần này bằng kết quả của mô hình."""
        ds = self.luu["nhiet"]
        dau, cuoi = sum(ds[-20:-10]) / 10, sum(ds[-10:]) / 10
        doc = (cuoi - dau) / 10
        kq, y = [], ds[-1]
        for i in range(SO_DU_DOAN):
            y += doc * .9 ** i + (cuoi - y) * .15
            kq.append(y)
        return kq

    def che_do(self, ten):
        """Dòng chữ nhỏ cho biết thiết bị đang làm gì."""
        if not self.bat[ten]:
            return "Đang tắt"
        return {"den": "Đang chiếu sáng", "loc": "Đang lọc tuần hoàn",
                "khi": "Đang cấp CO₂ cho cây" if self.bat["den"] else "Đang sủi O₂ cho cá",
                "quat": "Đang làm mát" if self.mat() else "Đang sưởi ấm"}[ten]

    def mat(self):
        return self.do["nhiet"] >= 26


# ---------------- BỂ CÁ CÓ GẮN THIẾT BỊ ----------------
class BeCaThongMinh(BeCa):
    """Bể cá cũ, thêm phần cảnh thay đổi theo thiết bị."""

    def __init__(self, ht, net=1.0):
        self.ht = ht
        self.duc, self.dong, self.goc = 0.0, 1.0, 0.0     # độ đục, sức dòng nước, góc cánh quạt
        super().__init__(net)
        self.bot = []

    def nhip(self):
        bat = self.ht.bat
        self.den = bat["den"]
        self.duc += ((0 if bat["loc"] else 1) - self.duc) * .006
        self.dong += ((1.25 if bat["loc"] else .25) - self.dong) * .03
        be_ca.DONG_NUOC = self.dong
        self.goc += 34
        # Bọt bên trái là CO₂ (nhỏ) hoặc O₂ (to), bọt bên phải là của máy lọc
        self.bot = [b for b in self.bot if b[1] > MAT + 12]
        for ten, x1, x2, y in (("khi", 70, 132, 536), ("loc", 1066, 1150, 330)):
            if bat[ten] and random.random() < (.55 if ten == "khi" else .3):
                to_hon = ten == "khi" and not bat["den"]
                self.bot.append([random.uniform(x1, x2), y, random.uniform(2, 4.4) if to_hon else random.uniform(.8, 2.2),
                                 random.uniform(0, 6)])
        super().nhip()

    def mousePressEvent(self, e):
        k, _, ly = self.khung()
        if (e.localPos().y() - ly) / k < 108:
            self.ht.gui_lenh("den", not self.ht.bat["den"])    # bấm vào đèn trong cảnh cũng đổi nút bên phải
            self.window().bang.update()
        else:
            super().mousePressEvent(e)

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        k, lx, ly = self.khung()
        p.translate(lx, ly)
        p.scale(k, k)
        if self.duc > .01:                 # tắt lọc lâu thì nước đục dần
            to(p, mau("#7d7c34", 105 * self.duc * (.4 + .6 * self.sang)))
            hop(p, 8, MAT, RONG - 21, CAO - MAT)
        if self.ht.bat["quat"]:
            (self.ve_quat if self.ht.mat() else self.ve_suoi)(p)
        p.end()

    def ve_quat(self, p):
        """Quạt mát kẹp trên thành bể, thổi xuống mặt nước."""
        x, y = 262, 146
        to(p, "#1b2026")
        hop(p, x - 6, y + 26, 12, 16, 3)
        to(p, dai_mau(x - 34, y - 34, x + 34, y + 34, (0, "#eef5fa"), (1, "#8fa3b3")))
        tron(p, x, y, 34)
        to(p, "#16364f")
        tron(p, x, y, 29)
        p.save()
        p.translate(x, y)
        p.rotate(self.goc)
        to(p, mau("#9fe4ff", 215))
        for _ in range(5):
            p.rotate(72)
            net(p, 0, 0, (8, -14, 4, -27), (17, -24, 15, -13), (10, -4, 0, 0))
        p.restore()
        to(p, "#eef5fa")
        tron(p, x, y, 6)
        for i in range(4):                 # luồng gió
            a = (self.t * 1.4 + i / 4) % 1
            but(p, mau("#e6fbff", 170 * sin(a * pi)), 2)
            net(p, x + 46 + 70 * a, y - 12 + i * 11 + 12 * a,
                (x + 58 + 70 * a, y - 18 + i * 11 + 12 * a, x + 72 + 70 * a, y - 8 + i * 11 + 12 * a))

    def ve_suoi(self, p):
        """Thanh sưởi thủy tinh phát sáng cam trong nước."""
        x, a = 1034, .75 + .25 * sin(self.t * 2)
        mem(p, x, 290, 75, 120, "#ff7a1e", 150 * a)
        but(p, "#101418", 3)
        net(p, x, 212, (x, 150, x + 24, 108))
        to(p, "#1b2026")
        hop(p, x - 9, 206, 18, 26, 5)
        to(p, dai_mau(x - 8, 0, x + 8, 0, (0, mau("#d8f6ff", 150)), (.4, mau("#ffffff", 60)), (1, mau("#d8f6ff", 150))))
        hop(p, x - 8, 230, 16, 128, 8)
        but(p, mau("#ff5a14", 255 * a), 3)
        for i in range(11):
            ke(p, x - 4, 244 + i * 9.5, x + 4, 249 + i * 9.5)


# ---------------- BẢNG ĐIỀU KHIỂN BÊN PHẢI ----------------
BR, BC = 404, 908                          # kích thước thiết kế của bảng, tự co giãn theo cửa sổ
THIET_BI = (("den", "Đèn thủy sinh"), ("loc", "Lọc nước"), ("khi", "CO₂ / Sủi O₂"), ("quat", "Quạt mát / Sưởi"))
CAM_BIEN = (("nhiet", "Nhiệt độ nước", "{:.1f} °C", NHIET_TOT), ("ph", "Độ pH", "{:.2f}", PH_TOT),
            ("tds", "TDS", "{:.0f} ppm", TDS_TOT), ("muc", "Mực nước", "{:.0f} %", MUC_TOT))
XANH_DAM, CHU_DAM = "#0d47a1", "#0b2545"


def chu(p, x, y, w, h, s, co, m, dam=False, can=Qt.AlignLeft):
    f = QFont("Segoe UI")
    f.setPixelSize(co)
    f.setBold(dam)
    p.setFont(f)
    p.setPen(QColor(m))
    p.drawText(QRectF(x, y, w, h), int(can | Qt.AlignVCenter), s)


def o_nut(i):
    """Vị trí hai nút ON, OFF của hàng thứ i."""
    y = 246 + i * 46
    return QRectF(268, y, 52, 28), QRectF(326, y, 52, 28)


O_PH, O_TDS = QRectF(276, 780, 48, 20), QRectF(328, 780, 48, 20)


class BangDieuKhien(QWidget):
    def __init__(self, ht):
        super().__init__()
        self.ht, self.bieu_do_2 = ht, "ph"
        self.setMouseTracking(True)
        self.hen = QTimer(self)
        self.hen.timeout.connect(self.doc)
        self.hen.start(CHU_KY)

    def doc(self):
        self.ht.cap_nhat()
        self.update()

    def khung(self):
        k = min(self.width() / BR, self.height() / BC)
        return k, (self.width() - BR * k) / 2, (self.height() - BC * k) / 2

    def nut_tai(self, e):
        """Tìm nút nằm dưới con chuột."""
        k, lx, ly = self.khung()
        pos = e.localPos()
        d = QPointF((pos.x() - lx) / k, (pos.y() - ly) / k)
        for i, (ten, _) in enumerate(THIET_BI):
            for o, bat in zip(o_nut(i), (True, False)):
                if o.contains(d):
                    return ten, bat
        for o, ten in ((O_PH, "ph"), (O_TDS, "tds")):
            if o.contains(d):
                return ten, None
        return None

    def mouseMoveEvent(self, e):
        self.setCursor(Qt.PointingHandCursor if self.nut_tai(e) else Qt.ArrowCursor)

    def mousePressEvent(self, e):
        nut = self.nut_tai(e)
        if nut and nut[1] is None:
            self.bieu_do_2 = nut[0]
        elif nut:
            self.ht.gui_lenh(*nut)
        self.update()

    # ----- Vẽ bảng -----
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        to(p, dai_mau(0, 0, self.width(), self.height(), (0, "#0a3fa8"), (.5, "#0b57cf"), (1, "#083a96")))
        p.drawRect(self.rect())
        k, lx, ly = self.khung()
        p.translate(lx, ly)
        p.scale(k, k)
        self.ve_tieu_de(p)
        self.ve_thong_tin(p)
        self.ve_khung(p, 198, 234, "ĐIỀU KHIỂN")
        for i, (ten, nhan) in enumerate(THIET_BI):
            self.ve_hang(p, i, ten, nhan)
        self.ve_khung(p, 440, 172, "CẢM BIẾN")
        for i, cb in enumerate(CAM_BIEN):
            self.ve_the(p, 22 + i % 2 * 183, 480 + i // 2 * 64, *cb)
        self.ve_khung(p, 620, 278, "BIỂU ĐỒ GIÁM SÁT")
        self.ve_bieu_do(p, 660, "Nhiệt độ nước (°C) - nét đứt: dự đoán", self.ht.luu["nhiet"], "#c62828", NHIET_TOT, 1,
                        self.ht.du_doan())
        if self.bieu_do_2 == "ph":
            self.ve_bieu_do(p, 778, "Độ pH", self.ht.luu["ph"], "#1565c0", PH_TOT, .4)
        else:
            self.ve_bieu_do(p, 778, "TDS (ppm)", self.ht.luu["tds"], "#00796b", TDS_TOT, 40)
        for o, ten, nhan in ((O_PH, "ph", "pH"), (O_TDS, "tds", "TDS")):
            self.ve_nut(p, o, nhan, self.bieu_do_2 == ten)
        p.end()

    def ve_tieu_de(self, p):
        p.setPen(QColor("#5cc8ff"))
        p.setBrush(dai_mau(12, 0, 392, 0, (0, "#0a3a94"), (1, "#1f7ae0")))
        p.drawRoundedRect(QRectF(12, 10, 380, 76), 12, 12)
        to(p, "#ffffff")
        tron(p, 50, 48, 27)
        to(p, "#ff8a1c")                   # biểu tượng cá
        net(p, 68, 47, (52, 30, 38, 46), (30, 38, 31, 48), (30, 58, 38, 50), (52, 64, 68, 47))
        to(p, "#0b2545")
        tron(p, 59, 45, 2.2)
        chu(p, 90, 16, 300, 24, "HỆ THỐNG ĐIỀU KHIỂN", 19, "#ffffff", True)
        chu(p, 90, 38, 300, 24, "VÀ GIÁM SÁT BỂ CÁ", 19, "#ffffff", True)
        chu(p, 90, 62, 300, 18, "Thông minh  •  An toàn  •  Tiện lợi", 12, "#d5ebff")

    def ve_thong_tin(self, p):
        """Khung thông tin trường, khoa, môn học và sinh viên."""
        giua, phai = Qt.AlignHCenter, Qt.AlignRight
        self.ve_nen_the(p, 12, 94, 380, 96)
        chu(p, 18, 99, 368, 22, TRUONG, 16, XANH_DAM, True, giua)
        chu(p, 18, 121, 368, 20, KHOA, 14, XANH_DAM, True, giua)
        chu(p, 18, 141, 368, 19, MON, 13, CHU_DAM, False, giua)
        but(p, "#8fd0ff", 1)
        ke(p, 26, 163, 378, 163)
        chu(p, 26, 165, 220, 21, HO_TEN, 13, CHU_DAM, True)
        chu(p, 248, 165, 130, 21, MSSV, 13, CHU_DAM, True, phai)

    def ve_khung(self, p, y, cao, ten):
        p.setPen(QColor("#5cc8ff"))
        p.setBrush(mau("#0a48b8", 150))
        p.drawRoundedRect(QRectF(12, y, 380, cao), 12, 12)
        to(p, mau("#062e80", 210))
        hop(p, 20, y + 8, 364, 26, 6)
        to(p, "#5cc8ff")
        hop(p, 29, y + 14, 4, 14, 2)
        chu(p, 41, y + 8, 300, 26, ten, 14, "#ffffff", True)

    def ve_nut(self, p, o, s, chon):
        to(p, XANH_DAM if chon else "#a9d3f5")
        p.drawRoundedRect(o, 6, 6)
        chu(p, o.x(), o.y(), o.width(), o.height(), s, 12, "#ffffff" if chon else "#4d7ea8", True, Qt.AlignHCenter)

    def ve_nen_the(self, p, x, y, w, h, vien="#8fd0ff"):
        p.setPen(QColor(vien))
        p.setBrush(dai_mau(0, y, 0, y + h, (0, "#e6f3ff"), (1, "#c3e0fa")))
        p.drawRoundedRect(QRectF(x, y, w, h), 10, 10)

    def ve_hang(self, p, i, ten, nhan):
        y, bat = 240 + i * 46, self.ht.bat[ten]
        self.ve_nen_the(p, 22, y, 360, 40)
        to(p, "#ffffff")
        tron(p, 46, y + 20, 17)
        p.save()
        p.translate(46, y + 20)
        self.ve_hinh(p, ten, bat)
        p.restore()
        chu(p, 72, y + 2, 196, 20, nhan, 14, CHU_DAM, True)
        chu(p, 72, y + 20, 196, 17, self.ht.che_do(ten), 11, "#1b7f4b" if bat else "#6b7f95")
        o_on, o_off = o_nut(i)
        self.ve_nut(p, o_on, "ON", bat)
        self.ve_nut(p, o_off, "OFF", not bat)

    def ve_the(self, p, x, y, ten, nhan, mau_so, tot):
        v = self.ht.do[ten]
        loi = "THẤP" if v < tot[0] else "CAO" if v > tot[1] else ""
        self.ve_nen_the(p, x, y, 177, 58, "#ff5252" if loi else "#8fd0ff")
        to(p, "#ffffff")
        tron(p, x + 27, y + 29, 19)
        p.save()
        p.translate(x + 27, y + 29)
        self.ve_hinh(p, ten, True)
        p.restore()
        chu(p, x + 54, y + 5, 120, 20, nhan, 12, "#35526e")
        chu(p, x + 54, y + 25, 120, 28, mau_so.format(v), 19, "#c62828" if loi else CHU_DAM, True)
        if loi:
            to(p, "#d32f2f")
            hop(p, x + 139, y + 4, 35, 15, 5)
            chu(p, x + 139, y + 4, 35, 15, loi, 10, "#ffffff", True, Qt.AlignHCenter)

    def ve_hinh(self, p, ten, bat):
        """Các biểu tượng nhỏ, tâm ở (0, 0)."""
        xam = "#9fb0c0"
        if ten == "den":
            to(p, "#ffc928" if bat else xam)
            tron(p, 0, -3, 8)
            hop(p, -4, 2, 8, 6, 1)
            to(p, "#5b6b7a")
            hop(p, -4, 7, 8, 5, 2)
        elif ten == "loc":
            but(p, "#1e88e5" if bat else xam, 2.4)
            for r, g in ((11, 40), (7, 160), (3.5, 280)):
                p.drawArc(QRectF(-r, -r, 2 * r, 2 * r), g * 16, 280 * 16)
        elif ten == "khi":
            for x, y, r in ((-4, 5, 5), (5, 0, 4), (-2, -7, 3), (6, -9, 2)):
                to(p, mau("#4fc3f7" if bat else xam, 120))
                tron(p, x, y, r)
                but(p, "#0288d1" if bat else xam, 1.3)
                tron(p, x, y, r)
        elif ten == "quat":
            mat = self.ht.mat()
            to(p, xam if not bat else "#039be5" if mat else "#f4511e")
            for _ in range(4):
                p.rotate(90)
                net(p, 0, 0, (7, -4, 5, -12), (-3, -13, -2, -6), (-1, -3, 0, 0))
            tron(p, 0, 0, 2.6)
        elif ten == "nhiet":
            to(p, "#cfd8dc")
            hop(p, -4, -14, 8, 22, 4)
            to(p, "#e53935")
            tron(p, 0, 8, 6.5)
            hop(p, -1.6, -7, 3.2, 14, 1.5)
        elif ten == "ph":
            to(p, dai_mau(-9, 0, 9, 0, (0, "#e53935"), (.35, "#fdd835"), (.65, "#43a047"), (1, "#3949ab")))
            hop(p, -13, -7, 26, 14, 4)
            chu(p, -13, -7, 26, 14, "pH", 11, "#ffffff", True, Qt.AlignHCenter)
        elif ten == "tds":
            to(p, "#29b6f6")
            net(p, 0, -13, (11, 0, 9, 8, 0, 11), (-9, 8, -11, 0, 0, -13))
            to(p, "#ffffff")
            for x, y in ((-3, 2), (3, 4), (0, -3)):
                tron(p, x, y, 1.6)
        else:
            to(p, "#4fc3f7")
            net(p, -10, 0, (-5, -4, 0, 0), (5, 4, 10, 0), (10, 11), (-10, 11))
            but(p, "#0b5394", 1.8)
            net(p, -10, -11, (-10, 11), (10, 11), (10, -11))

    def ve_bieu_do(self, p, y, ten, ds, m, tot, khoang, du_doan=()):
        to(p, "#dcedfd")
        hop(p, 22, y, 360, 114, 6)
        chu(p, 32, y + 3, 340, 20, ten, 12, CHU_DAM, True)
        x0, y0, w, h = 60, y + 27, 310, 65
        to(p, "#b5d8fa")
        hop(p, x0, y0, w, h)
        tat = list(ds) + list(du_doan)
        duoi, tren = min(tat), max(tat)
        them = max(khoang, (tren - duoi) * .25)
        duoi, tren = duoi - them, tren + them
        so_x = SO_MAU + SO_DU_DOAN if du_doan else SO_MAU

        def cho(i, v):
            return QPointF(x0 + w * i / so_x, y0 + h * (tren - v) / (tren - duoi))

        p.save()                           # dải xanh lá là khoảng tốt
        p.setClipRect(QRectF(x0, y0, w, h))
        to(p, mau("#43a047", 45))
        hop(p, x0, cho(0, tot[1]).y(), w, cho(0, tot[0]).y() - cho(0, tot[1]).y())
        p.restore()
        for i in range(5):
            v = duoi + (tren - duoi) * i / 4
            yy = cho(0, v).y()
            but(p, mau("#ffffff", 170), .8)
            ke(p, x0, yy, x0 + w, yy)
            chu(p, 22, yy - 8, 34, 16, "{:.{}f}".format(v, 0 if v > 50 else 1), 10, "#35526e", False, Qt.AlignRight)
        for i in range(0, so_x + 1, 10):
            xx = cho(i, duoi).x()
            but(p, mau("#ffffff", 170), .8)
            ke(p, xx, y0, xx, y0 + h)
            chu(p, xx - 15, y0 + h + 2, 30, 16, str(i), 10, "#35526e", False, Qt.AlignHCenter)
        but(p, m, 2)
        p.drawPolyline(QPolygonF([cho(i, v) for i, v in enumerate(ds)]))
        if du_doan:
            but_cu = p.pen()
            but_cu.setCapStyle(Qt.FlatCap)
            but_cu.setDashPattern([3, 2])
            p.setPen(but_cu)
            p.drawPolyline(QPolygonF([cho(len(ds) - 1 + i, v) for i, v in enumerate([ds[-1], *du_doan])]))


# ---------------- CỬA SỔ CHÍNH ----------------
class CuaSo(QWidget):
    def __init__(self, net=1.0):
        super().__init__()
        self.setWindowTitle("Hệ thống điều khiển và giám sát bể cá thủy sinh")
        self.ht = HeThong()
        self.be, self.bang = BeCaThongMinh(self.ht, net), BangDieuKhien(self.ht)
        self.be.setMinimumSize(480, 360)
        hang = QHBoxLayout(self)
        hang.setContentsMargins(0, 0, 0, 0)
        hang.setSpacing(0)
        hang.addWidget(self.be, 3)         # bể cá 3 phần
        hang.addWidget(self.bang, 1)       # bảng điều khiển 1 phần


if __name__ == "__main__":
    # PyQt5 không tự co giãn theo tỉ lệ màn hình (125%, 150%...) như PyQt6 nên phải bật ở đây
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    if hasattr(Qt, "HighDpiScaleFactorRoundingPolicy"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    man_hinh = app.primaryScreen()
    vung = man_hinh.availableGeometry()
    rong = min(vung.width() * .97, vung.height() * .92 * 16 / 9)
    cua_so = CuaSo(max(1.0, min(2.0, rong * .75 / RONG * man_hinh.devicePixelRatio())))
    cua_so.resize(int(rong), int(rong * 9 / 16))
    cua_so.show()
    sys.exit(app.exec_())
