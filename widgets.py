"""Các hình vector và đồ thị dùng QPainter, không cần tải ảnh hay QtCharts."""
from PyQt5.QtCore import Qt, QRectF, QPointF, QSize
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen, QLinearGradient, QFont
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QWidget, QPushButton

ICONS = {
    "brand": '<path d="M2 11 12 2l10 9v11h-7v-7H9v7H2z"/><path d="m11 6-3 6h5l-2 5"/>',
    "room": '<path d="M2 18V9h20v9M2 14h20M2 20v2M22 20v2M5 10V6h14v4M5 10h5v4M14 10h5v4"/>',
    "light": '<path d="M9 18c0-2-4-4-4-8a7 7 0 0 1 14 0c0 4-4 6-4 8M9 18h6M9 21h6M10 24h4M12 0v-2M2 3L0 1M22 3l2-2"/>',
    "ac": '<path d="M12 1v22M2.5 6.5l19 11M2.5 17.5l19-11M8 3l4 4 4-4M8 21l4-4 4 4M2 11l5-1-1-5M22 13l-5 1 1 5M6 19l1-5-5-1M18 5l-1 5 5 1"/>',
    "fan": '<circle cx="12" cy="12" r="2.4"/><path d="M11 9C4 6 8-1 13 2c4 2 1 6 0 7M15 12c6-5 10 2 5 5-4 3-6-2-6-3M11 15c1 8-7 8-8 2-1-5 5-4 6-4"/>',
}


class IconBadge(QWidget):
    def __init__(self, kind, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.active = True
        self.color, self.background = {
            "light": ("#f3d18d", "#413b2c"),
            "ac": ("#8ad9f0", "#1d4353"),
            "fan": ("#c2adf5", "#3b3159"),
            "brand": ("#a5f7e7", "#1a4548"),
            "room": ("#b3d6ea", "#203447"),
        }[kind]
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-3 -3 30 30">'
               '<g fill="none" stroke="' + self.color + '" stroke-width="1.5" stroke-linecap="round" '
               'stroke-linejoin="round">' + ICONS[kind] + '</g></svg>')
        self.renderer = QSvgRenderer(svg.encode(), self)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.background))
        p.drawRoundedRect(QRectF(self.rect()), 11, 11)
        self.renderer.render(p, QRectF(7, 7, self.width()-14, self.height()-14))


class ToggleSwitch(QPushButton):
    """Công tắc gạt; giữ nguyên tín hiệu clicked/toggled của QPushButton."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(50, 29)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName("Công tắc bật tắt")

    def sizeHint(self):
        return QSize(50, 29)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        checked = self.isChecked()
        p.setBrush(QColor("#83ddd0" if checked else "#39495e"))
        p.setPen(QPen(QColor("#b5f4e9" if checked else "#58697d"), 1))
        p.drawRoundedRect(QRectF(1, 2, 48, 25), 12.5, 12.5)
        p.setBrush(QColor("#102e35" if checked else "#c0cfdf"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(28 if checked else 5, 6, 17, 17))
        if self.hasFocus():
            p.setPen(QPen(QColor("#b7efff"), 1, Qt.DotLine))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(0.5, 0.5, 49, 28), 13, 13)


class TemperatureArt(QWidget):
    """Minh họa căn phòng bằng vector, màu đèn đổi theo công tắc thật."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.light = True

    def set_state(self, light):
        self.light = light
        self.update()

    def paintEvent(self, event):
        glow = "#ead38d" if self.light else "#6a8290"
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 128">
        <defs><linearGradient id="glass" x2="1" y2="1"><stop stop-color="#75cfdb" stop-opacity=".35"/><stop offset="1" stop-color="#79adce" stop-opacity=".06"/></linearGradient></defs>
        <path d="M15 105 100 122l107-18-89-18Z" fill="#254959" opacity=".45"/>
        <path d="M27 28v74l82 17V46Z" fill="#1d3e4b" stroke="#4b7481"/>
        <path d="M109 46v73l84-20V24Z" fill="#183444" stroke="#4b7481"/>
        <path d="M127 40v38l44-10V31Z" fill="url(#glass)" stroke="#7db6c2"/>
        <path d="M149 35v38m-22-14 44-11" stroke="#7db6c2" opacity=".7"/>
        <path d="M111 18v34" stroke="#94c4ca"/>
        <path d="m96 52 15-14 15 14Z" fill="{glow}"/>
        <ellipse cx="112" cy="67" rx="26" ry="12" fill="{glow}" opacity=".05"/>
        <path d="M52 73v20l47 11 50-11V74l-47 10Z" fill="#527b87" stroke="#94bdc3"/>
        <path d="m52 73 49-12 48 13-47 10Z" fill="#638a95" stroke="#94bdc3"/>
        <path d="m61 68 29-7 19 5-29 8Z" fill="#bad5cd"/>
        <path d="m111 67 20 5 10-2-20-5Z" fill="#88b8be"/>
        <path d="M64 96v7m71-6v7" stroke="#7195a0" stroke-width="3"/>
        <path d="m175 88 12-2-2 15-9 2Z" fill="#a4cec1"/>
        <path d="M181 89V69m0 10c-14 0-13-10-13-10 12 0 13 10 13 10Zm0 2c13-1 13-11 13-11-11 1-13 11-13 11Z" fill="#70baa0" stroke="#9bd6bb"/>
        </svg>'''
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        QSvgRenderer(svg.encode()).render(painter, QRectF(self.rect()))


class WeatherArt(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.code = 2

    def set_code(self, code):
        self.code = code
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(self.width()/90, self.height()/75)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(248,202,114,18)); painter.drawEllipse(QRectF(23,0,60,60))
        painter.setBrush(QColor("#f2ca7f")); painter.drawEllipse(QRectF(38,12,31,31))
        if self.code != 0:
            painter.setBrush(QColor("#85b8d0"))
            path=QPainterPath(); path.setFillRule(Qt.WindingFill)
            path.addEllipse(QRectF(17,30,31,25)); path.addEllipse(QRectF(35,23,33,32)); path.addEllipse(QRectF(57,34,19,20)); path.addRoundedRect(QRectF(27,40,43,17),8,8)
            painter.drawPath(path)
            if self.code >= 51:
                painter.setPen(QPen(QColor("#8adce9"),2,Qt.SolidLine,Qt.RoundCap))
                for x in [32,47,62]: painter.drawLine(QPointF(x,63),QPointF(x-3,69))


class ForecastChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.weather = None
        self.setMinimumHeight(155)

    def set_weather(self, weather):
        self.weather = weather
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(QFont("Segoe UI", 8))
        w = self.weather
        if not w or not w.ai_forecast:
            p.setPen(QColor("#adbed0"))
            p.drawText(self.rect(), Qt.AlignCenter, "Kết nối thời tiết để xem dự báo 6 giờ tiếp theo")
            return
        plot = QRectF(33, 26, self.width()-49, self.height()-51)
        vals = w.ai_forecast + w.api_forecast
        low, high = min(vals)-0.8, max(vals)+0.8
        def point(i, value):
            return QPointF(plot.left()+i*plot.width()/5,
                           plot.bottom()-(value-low)/(high-low)*plot.height())
        for j in range(3):
            value=low+(high-low)*j/2
            y=point(0,value).y()
            p.setPen(QPen(QColor("#26374d"), 1, Qt.DashLine))
            p.drawLine(QPointF(plot.left(),y), QPointF(plot.right(),y))
            p.setPen(QColor("#afc0d2"))
            p.drawText(QRectF(0,y-8,28,16), Qt.AlignRight|Qt.AlignVCenter, f"{value:.0f}°")
        ai_path=QPainterPath(point(0,w.ai_forecast[0]))
        for i,val in enumerate(w.ai_forecast[1:],1): ai_path.lineTo(point(i,val))
        area=QPainterPath(ai_path)
        area.lineTo(plot.bottomRight());area.lineTo(plot.bottomLeft());area.closeSubpath()
        gradient=QLinearGradient(0,plot.top(),0,plot.bottom())
        gradient.setColorAt(0,QColor(103,216,226,55));gradient.setColorAt(1,QColor(103,216,226,0))
        p.fillPath(area,gradient)
        reference=QPainterPath(point(0,w.api_forecast[0]))
        for i,val in enumerate(w.api_forecast[1:],1): reference.lineTo(point(i,val))
        p.setPen(QPen(QColor("#edc27e"),1.8,Qt.DashLine));p.drawPath(reference)
        p.setPen(QPen(QColor("#8bdde3"),2.6));p.drawPath(ai_path)
        for i,val in enumerate(w.ai_forecast):
            pt=point(i,val)
            p.setBrush(QColor("#111d2d"));p.setPen(QPen(QColor("#8bdde3"),2))
            p.drawEllipse(pt,3,3)
            p.setPen(QColor("#c5f6fa"))
            label_x = pt.x() + (3 if i == 0 else -48 if i == 5 else -25)
            p.drawText(QRectF(label_x,pt.y()-21,50,16),Qt.AlignCenter,f"{val:.1f}°")
            p.setPen(QColor("#afc0d2"))
            p.drawText(QRectF(pt.x()-22,plot.bottom()+6,44,16),Qt.AlignCenter,w.future_times[i].strftime('%H:%M'))
        p.setPen(QPen(QColor("#8bdde3"),2.6));p.drawLine(34,8,48,8)
        p.setPen(QColor("#b8ead6"));p.drawText(54,12,"AI 6 giờ tới")
        p.setPen(QPen(QColor("#edc27e"),1.8,Qt.DashLine));p.drawLine(162,8,177,8)
        p.setPen(QColor("#ecd09d"));p.drawText(183,12,"Tham chiếu demo" if w.demo else "Open-Meteo")
