from __future__ import annotations
from pathlib import Path

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from rsc_maclab.core.identity import (
    get_network_identities,
)
from rsc_maclab.core.mac_analyzer import (
    analyze_mac,
)
from rsc_maclab.core.mac_generator import (
    generate_for_vendor,
    generate_random_mac,
    generate_same_oui,
    list_known_vendors,
)

from rsc_maclab.core.mac_changer import (
    MacChangeError,
    get_current_mac,
    get_permanent_mac,
    is_mac_modified,
    restore_permanent_mac,
    set_mac,
)


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.identities = []

        #
        # MAC original detectada durante esta sesión.
        # Se conserva aunque luego refresquemos la interfaz.
        #
        self.original_macs: dict[str, str] = {}

        self.setWindowTitle(
            "RSC MacLab"
        )

        icon_path = (
            Path(__file__)
            .resolve()
            .parents[1]
            / "assets"
            / "rsc-maclab.png"
        )

        if icon_path.is_file():
            self.setWindowIcon(
                QIcon(
                    str(icon_path)
                )
            )

        self.resize(
            1050,
            720,
        )

        self.build_ui()
        self.load_interfaces()

    def build_ui(self):

        scroll = QScrollArea()

        scroll.setWidgetResizable(
            True
        )

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.setCentralWidget(
            scroll
        )

        central = QWidget()

        scroll.setWidget(
            central
        )

        main_layout = QVBoxLayout(
            central
        )

        main_layout.setContentsMargins(
            30,
            25,
            30,
            35,
        )

        main_layout.setSpacing(
            20
        )

        # ==========================================
        # HEADER
        # ==========================================

        title = QLabel(
            "RSC MacLab"
        )

        title.setObjectName(
            "title"
        )

        subtitle = QLabel(
            "Network Identity & MAC Laboratory"
        )

        subtitle.setObjectName(
            "subtitle"
        )

        main_layout.addWidget(
            title
        )

        main_layout.addWidget(
            subtitle
        )

        # ==========================================
        # INTERFACE SELECTOR
        # ==========================================

        selector_frame = QFrame()
        selector_frame.setObjectName(
            "panel"
        )

        selector_layout = QHBoxLayout(
            selector_frame
        )

        selector_label = QLabel(
            "Interfaz de red:"
        )

        self.interface_combo = QComboBox()

        self.interface_combo.currentIndexChanged.connect(
            self.interface_changed
        )

        refresh_button = QPushButton(
            "Actualizar"
        )

        refresh_button.clicked.connect(
            self.load_interfaces
        )

        selector_layout.addWidget(
            selector_label
        )

        selector_layout.addWidget(
            self.interface_combo,
            1,
        )

        selector_layout.addWidget(
            refresh_button
        )

        main_layout.addWidget(
            selector_frame
        )

        # ==========================================
        # CURRENT IDENTITY
        # ==========================================

        current_frame = QFrame()
        current_frame.setObjectName(
            "panel"
        )

        current_layout = QVBoxLayout(
            current_frame
        )

        section_title = QLabel(
            "IDENTIDAD ACTUAL"
        )

        section_title.setObjectName(
            "sectionTitle"
        )

        current_layout.addWidget(
            section_title
        )

        info_grid = QGridLayout()

        self.value_interface = QLabel("-")
        self.value_type = QLabel("-")
        self.value_state = QLabel("-")
        self.value_ipv4 = QLabel("-")
        self.value_mac = QLabel("-")
        self.value_permanent_mac = QLabel("-")
        self.value_mac_status = QLabel("-")
        self.value_oui = QLabel("-")
        self.value_vendor = QLabel("-")
        self.value_ig = QLabel("-")
        self.value_ul = QLabel("-")
        self.value_scope = QLabel("-")

        fields = [
            (
                "Interfaz",
                self.value_interface,
            ),
            (
                "Tipo",
                self.value_type,
            ),
            (
                "Estado",
                self.value_state,
            ),
            (
                "IPv4",
                self.value_ipv4,
            ),
            (
                "MAC actual",
                self.value_mac,
            ),
            (
                "MAC permanente",
                self.value_permanent_mac,
            ),
            (
                "Estado MAC",
                self.value_mac_status,
            ),
            (
                "OUI",
                self.value_oui,
            ),
            (
                "Fabricante",
                self.value_vendor,
            ),
            (
                "I/G",
                self.value_ig,
            ),
            (
                "U/L",
                self.value_ul,
            ),
            (
                "Clasificación",
                self.value_scope,
            ),
        ]

        for row, (
            label_text,
            value_widget,
        ) in enumerate(fields):

            label = QLabel(
                f"{label_text}:"
            )

            label.setObjectName(
                "fieldLabel"
            )

            value_widget.setObjectName(
                "fieldValue"
            )

            value_widget.setTextInteractionFlags(
                Qt.TextSelectableByMouse
            )

            info_grid.addWidget(
                label,
                row,
                0,
            )

            info_grid.addWidget(
                value_widget,
                row,
                1,
            )

        current_layout.addLayout(
            info_grid
        )

        main_layout.addWidget(
            current_frame
        )

        # ==========================================
        # NEW IDENTITY
        # ==========================================

        new_frame = QFrame()
        new_frame.setObjectName(
            "panel"
        )

        new_layout = QVBoxLayout(
            new_frame
        )

        new_title = QLabel(
            "NUEVA IDENTIDAD"
        )

        new_title.setObjectName(
            "sectionTitle"
        )

        new_layout.addWidget(
            new_title
        )

        mode_label = QLabel(
            "Modo de cambio"
        )

        mode_label.setObjectName(
            "fieldLabel"
        )

        new_layout.addWidget(
            mode_label
        )

        mode_layout = QHBoxLayout()

        self.mode_group = QButtonGroup(
            self
        )

        self.mode_random = QRadioButton(
            "Aleatoria"
        )

        self.mode_same_oui = QRadioButton(
            "Conservar OUI"
        )

        self.mode_vendor = QRadioButton(
            "Fabricante"
        )

        self.mode_manual = QRadioButton(
            "Manual"
        )

        self.mode_group.addButton(
            self.mode_random,
            0,
        )

        self.mode_group.addButton(
            self.mode_same_oui,
            1,
        )

        self.mode_group.addButton(
            self.mode_vendor,
            2,
        )

        self.mode_group.addButton(
            self.mode_manual,
            3,
        )

        mode_layout.addWidget(
            self.mode_random
        )

        mode_layout.addWidget(
            self.mode_same_oui
        )

        mode_layout.addWidget(
            self.mode_vendor
        )

        mode_layout.addWidget(
            self.mode_manual
        )

        mode_layout.addStretch()

        new_layout.addLayout(
            mode_layout
        )

        self.mode_random.setChecked(
            True
        )

        self.new_mac = QLineEdit()

        self.new_mac.setPlaceholderText(
            "Nueva dirección MAC"
        )

        new_layout.addWidget(
            self.new_mac
        )

        self.vendor_combo = QComboBox()

        self.vendor_combo.addItems(
            list_known_vendors()
        )

        new_layout.addWidget(
            self.vendor_combo
        )

        action_layout = QHBoxLayout()

        self.generate_button = QPushButton(
            "Generar MAC"
        )

        self.generate_button.clicked.connect(
            self.generate_from_mode
        )

        self.validate_manual_button = QPushButton(
            "Validar MAC manual"
        )

        self.validate_manual_button.clicked.connect(
            self.validate_manual_mac
        )

        action_layout.addWidget(
            self.generate_button
        )

        action_layout.addWidget(
            self.validate_manual_button
        )

        new_layout.addLayout(
            action_layout
        )

        analyze_button = QPushButton(
            "Analizar nueva MAC"
        )

        analyze_button.setObjectName(
            "primaryButton"
        )

        analyze_button.clicked.connect(
            self.analyze_new_mac
        )

        new_layout.addWidget(
            analyze_button
        )

        self.analysis_result = QLabel(
            "Seleccione un modo y genere o escriba una MAC."
        )

        self.analysis_result.setWordWrap(
            True
        )

        self.analysis_result.setObjectName(
            "analysis"
        )

        new_layout.addWidget(
            self.analysis_result
        )

        #
        # CAMBIO REAL DE IDENTIDAD
        #
        change_layout = QHBoxLayout()

        self.apply_mac_button = QPushButton(
            "APLICAR NUEVA MAC"
        )

        self.apply_mac_button.setObjectName(
            "applyButton"
        )

        self.apply_mac_button.clicked.connect(
            self.apply_new_mac
        )

        self.restore_mac_button = QPushButton(
            "RESTAURAR ORIGINAL"
        )

        self.restore_mac_button.setObjectName(
            "restoreButton"
        )

        self.restore_mac_button.clicked.connect(
            self.restore_original_mac
        )

        change_layout.addWidget(
            self.apply_mac_button
        )

        change_layout.addWidget(
            self.restore_mac_button
        )

        new_layout.addLayout(
            change_layout
        )

        main_layout.addWidget(
            new_frame
        )

        self.mode_group.buttonClicked.connect(
            self.update_change_mode
        )

        self.update_change_mode()

        # ==========================================
        # FOOTER
        # ==========================================

        footer = QFrame()

        footer.setObjectName(
            "footer"
        )

        footer_layout = QVBoxLayout(
            footer
        )

        footer_layout.setContentsMargins(
            15,
            14,
            15,
            14,
        )

        footer_layout.setSpacing(
            4
        )

        footer_brand = QLabel(
            "RSC MacLab  •  Routing  •  Switching  •  Cyber"
        )

        footer_brand.setObjectName(
            "footerBrand"
        )

        footer_brand.setAlignment(
            Qt.AlignCenter
        )

        footer_developer = QLabel(
            "Desarrollado por Eddy Infante M"
        )

        footer_developer.setObjectName(
            "footerDeveloper"
        )

        footer_developer.setAlignment(
            Qt.AlignCenter
        )

        footer_notice = QLabel(
            "Herramienta desarrollada con fines "
            "educativos y de laboratorio."
        )

        footer_notice.setObjectName(
            "footerNotice"
        )

        footer_notice.setAlignment(
            Qt.AlignCenter
        )

        footer_layout.addWidget(
            footer_brand
        )

        footer_layout.addWidget(
            footer_developer
        )

        footer_layout.addWidget(
            footer_notice
        )

        main_layout.addWidget(
            footer
        )

        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #050a0f;
            }

            QWidget {
                color: #e8f1f7;
                font-family: Arial;
                font-size: 14px;
            }

            QLabel#title {
                color: #00a8ff;
                font-size: 32px;
                font-weight: bold;
            }

            QLabel#subtitle {
                color: #8fa7b8;
                font-size: 15px;
                margin-bottom: 8px;
            }

            QFrame#panel {
                background-color: #09131d;
                border: 1px solid #17334a;
                border-radius: 10px;
                padding: 10px;
            }

            QLabel#sectionTitle {
                color: #58d8ff;
                font-size: 16px;
                font-weight: bold;
                padding-bottom: 8px;
            }

            QLabel#fieldLabel {
                color: #8fa7b8;
                font-weight: bold;
                min-width: 130px;
            }

            QLabel#fieldValue {
                color: #edf6fc;
            }

            QComboBox,
            QLineEdit {
                background-color: #02070c;
                color: #edf6fc;
                border: 1px solid #21445f;
                border-radius: 6px;
                padding: 9px;
                min-height: 20px;
            }

            QPushButton {
                background-color: #0c2233;
                color: #dff6ff;
                border: 1px solid #1875a8;
                border-radius: 6px;
                padding: 10px 16px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #12334b;
                border-color: #00a8ff;
            }

            QPushButton#primaryButton {
                background-color: #008dcc;
                color: #001018;
                border-color: #00a8ff;
            }

            QPushButton#primaryButton:hover {
                background-color: #58d8ff;
            }

            QPushButton#applyButton {
                background-color: #087f5b;
                color: #ffffff;
                border: 1px solid #38d996;
                font-size: 14px;
                padding: 12px;
            }

            QPushButton#applyButton:hover {
                background-color: #0aa875;
                border-color: #4cff91;
            }

            QPushButton#restoreButton {
                background-color: #49202a;
                color: #ffffff;
                border: 1px solid #ff5269;
                font-size: 14px;
                padding: 12px;
            }

            QPushButton#restoreButton:hover {
                background-color: #682a38;
                border-color: #ff304f;
            }

            QLabel#analysis {
                background-color: #02070c;
                border: 1px solid #17334a;
                border-radius: 6px;
                padding: 12px;
                color: #bdeaff;
            }

            QLabel#notice {
                color: #4cff91;
                padding: 8px;
            }

            QFrame#footer {
                background-color: #03080d;
                border-top: 1px solid #17334a;
                border-radius: 0px;
                margin-top: 8px;
            }

            QLabel#footerBrand {
                color: #58d8ff;
                font-size: 13px;
                font-weight: bold;
            }

            QLabel#footerDeveloper {
                color: #d9e6ef;
                font-size: 12px;
            }

            QLabel#footerNotice {
                color: #6f8798;
                font-size: 11px;
            }
            """
        )

    def load_interfaces(self):

        try:
            self.identities = (
                get_network_identities()
            )

        except Exception as exc:
            QMessageBox.critical(
                self,
                "RSC MacLab",
                f"No fue posible leer las interfaces:\n{exc}",
            )
            return

        self.interface_combo.blockSignals(
            True
        )

        self.interface_combo.clear()

        for identity in self.identities:
            interface_name = (
                identity.interface.name
            )

            self.interface_combo.addItem(
                interface_name
            )

            #
            # Guardar solamente la primera MAC observada.
            # Los refrescos posteriores no la reemplazan.
            #
            if interface_name not in self.original_macs:
                self.original_macs[
                    interface_name
                ] = identity.mac_analysis.mac

        self.interface_combo.blockSignals(
            False
        )

        if self.identities:
            self.interface_combo.setCurrentIndex(
                0
            )

            self.show_identity(
                0
            )

    def interface_changed(
        self,
        index,
    ):

        if index < 0:
            return

        self.show_identity(
            index
        )

    def show_identity(
        self,
        index,
    ):

        if (
            index < 0
            or index >= len(self.identities)
        ):
            return

        identity = self.identities[
            index
        ]

        interface = identity.interface
        analysis = identity.mac_analysis

        self.value_interface.setText(
            interface.name
        )

        self.value_type.setText(
            interface.interface_type
        )

        self.value_state.setText(
            interface.state
        )

        self.value_ipv4.setText(
            ", ".join(interface.ipv4)
            if interface.ipv4
            else "Sin IPv4"
        )

        self.value_mac.setText(
            analysis.mac
        )

        try:
            permanent_mac = get_permanent_mac(
                interface.name
            )

            modified = (
                analysis.mac
                != permanent_mac
            )

            self.value_permanent_mac.setText(
                permanent_mac
            )

            if modified:
                self.value_mac_status.setText(
                    "Modificada"
                )
            else:
                self.value_mac_status.setText(
                    "Original"
                )

        except MacChangeError:
            self.value_permanent_mac.setText(
                "No disponible"
            )

            self.value_mac_status.setText(
                "Desconocido"
            )

        self.value_oui.setText(
            analysis.oui or "-"
        )

        self.value_vendor.setText(
            analysis.vendor
        )

        self.value_ig.setText(
            analysis.individual_group
        )

        self.value_ul.setText(
            analysis.universal_local
        )

        self.value_scope.setText(
            analysis.address_scope
        )

    def current_mac(self):

        index = (
            self.interface_combo.currentIndex()
        )

        if (
            index < 0
            or index >= len(self.identities)
        ):
            return None

        return (
            self.identities[index]
            .mac_analysis.mac
        )

    def update_change_mode(self):
        manual_mode = (
            self.mode_manual.isChecked()
        )

        vendor_mode = (
            self.mode_vendor.isChecked()
        )

        self.new_mac.setReadOnly(
            not manual_mode
        )

        self.vendor_combo.setEnabled(
            vendor_mode
        )

        self.validate_manual_button.setEnabled(
            manual_mode
        )

        if manual_mode:
            self.new_mac.clear()

            self.new_mac.setPlaceholderText(
                "Ejemplo: 02:11:22:33:44:55"
            )

            self.analysis_result.setText(
                "Escriba una MAC manual y valídela."
            )

        else:
            self.new_mac.setPlaceholderText(
                "La MAC se generará automáticamente."
            )

    def generate_from_mode(self):
        if self.mode_random.isChecked():
            self.generate_random()
            return

        if self.mode_same_oui.isChecked():
            self.generate_same_vendor()
            return

        if self.mode_vendor.isChecked():
            self.generate_vendor()
            return

        if self.mode_manual.isChecked():
            self.validate_manual_mac()
            return

    def validate_manual_mac(self):
        mac = (
            self.new_mac
            .text()
            .strip()
        )

        if not mac:
            self.analysis_result.setText(
                "Debe escribir una dirección MAC."
            )
            return

        analysis = analyze_mac(
            mac
        )

        if not analysis.valid:
            self.analysis_result.setText(
                "✗ Formato de MAC inválido."
            )
            return

        if (
            analysis.individual_group
            != "Individual / Unicast"
        ):
            self.analysis_result.setText(
                "✗ La MAC es válida, pero es Multicast. "
                "Para una interfaz normal debe utilizar una MAC Unicast."
            )
            return

        self.new_mac.setText(
            analysis.mac
        )

        self.analysis_result.setText(
            "✓ MAC manual válida.\n"
            f"MAC: {analysis.mac}\n"
            f"OUI: {analysis.oui or '-'}\n"
            f"Fabricante: {analysis.vendor}\n"
            f"U/L: {analysis.universal_local}\n"
            f"Clasificación: {analysis.address_scope}"
        )

    def current_interface_name(self):
        index = (
            self.interface_combo
            .currentIndex()
        )

        if (
            index < 0
            or index >= len(self.identities)
        ):
            return None

        return (
            self.identities[index]
            .interface.name
        )

    def refresh_after_change(
        self,
        interface_name: str,
    ):
        self.load_interfaces()

        index = (
            self.interface_combo
            .findText(
                interface_name
            )
        )

        if index >= 0:
            self.interface_combo.setCurrentIndex(
                index
            )

            self.show_identity(
                index
            )

    def apply_new_mac(self):
        interface = (
            self.current_interface_name()
        )

        if not interface:
            QMessageBox.warning(
                self,
                "RSC MacLab",
                "No hay una interfaz seleccionada.",
            )
            return

        requested = (
            self.new_mac
            .text()
            .strip()
        )

        if not requested:
            QMessageBox.warning(
                self,
                "RSC MacLab",
                "Debe generar o escribir una nueva MAC.",
            )
            return

        analysis = analyze_mac(
            requested
        )

        if not analysis.valid:
            QMessageBox.warning(
                self,
                "RSC MacLab",
                "La nueva dirección MAC no es válida.",
            )
            return

        if (
            analysis.individual_group
            != "Individual / Unicast"
        ):
            QMessageBox.warning(
                self,
                "RSC MacLab",
                "La nueva MAC debe ser Individual / Unicast.",
            )
            return

        try:
            current = get_current_mac(
                interface
            )

        except MacChangeError as exc:
            QMessageBox.critical(
                self,
                "RSC MacLab",
                str(exc),
            )
            return

        if current == analysis.mac:
            QMessageBox.information(
                self,
                "RSC MacLab",
                "La interfaz ya utiliza esa dirección MAC.",
            )
            return

        answer = QMessageBox.question(
            self,
            "Aplicar nueva MAC",
            (
                f"Interfaz: {interface}\n\n"
                f"MAC actual:\n{current}\n\n"
                f"Nueva MAC:\n{analysis.mac}\n\n"
                f"Fabricante: {analysis.vendor}\n"
                f"Clasificación: {analysis.address_scope}\n\n"
                "La interfaz de red se desconectará "
                "brevemente durante el cambio.\n\n"
                "¿Desea continuar?"
            ),
            QMessageBox.Yes
            | QMessageBox.No,
            QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        self.apply_mac_button.setEnabled(
            False
        )

        self.restore_mac_button.setEnabled(
            False
        )

        QApplication.processEvents()

        try:
            result = set_mac(
                interface,
                analysis.mac,
            )

        except MacChangeError as exc:
            QMessageBox.critical(
                self,
                "RSC MacLab",
                (
                    "No fue posible cambiar la MAC.\n\n"
                    f"{exc}"
                ),
            )

            self.apply_mac_button.setEnabled(
                True
            )

            self.restore_mac_button.setEnabled(
                True
            )

            self.refresh_after_change(
                interface
            )

            return

        self.apply_mac_button.setEnabled(
            True
        )

        self.restore_mac_button.setEnabled(
            True
        )

        self.refresh_after_change(
            interface
        )

        if result.changed:
            QMessageBox.information(
                self,
                "RSC MacLab",
                (
                    "MAC modificada correctamente.\n\n"
                    f"Interfaz: {result.interface}\n"
                    f"Anterior: {result.previous_mac}\n"
                    f"Actual:   {result.current_mac}"
                ),
            )

        else:
            QMessageBox.information(
                self,
                "RSC MacLab",
                "No fue necesario realizar ningún cambio.",
            )

    def restore_original_mac(self):
        interface = (
            self.current_interface_name()
        )

        if not interface:
            QMessageBox.warning(
                self,
                "RSC MacLab",
                "No hay una interfaz seleccionada.",
            )
            return

        try:
            current = get_current_mac(
                interface
            )

            permanent = get_permanent_mac(
                interface
            )

        except MacChangeError as exc:
            QMessageBox.critical(
                self,
                "RSC MacLab",
                str(exc),
            )
            return

        if current == permanent:
            QMessageBox.information(
                self,
                "RSC MacLab",
                "La interfaz ya utiliza su MAC permanente.",
            )
            return

        answer = QMessageBox.question(
            self,
            "Restaurar MAC permanente",
            (
                f"Interfaz: {interface}\n\n"
                f"MAC actual:\n{current}\n\n"
                f"MAC permanente:\n{permanent}\n\n"
                "¿Desea restaurar la identidad original?"
            ),
            QMessageBox.Yes
            | QMessageBox.No,
            QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        self.apply_mac_button.setEnabled(
            False
        )

        self.restore_mac_button.setEnabled(
            False
        )

        QApplication.processEvents()

        try:
            result = restore_permanent_mac(
                interface
            )

        except MacChangeError as exc:
            QMessageBox.critical(
                self,
                "RSC MacLab",
                (
                    "No fue posible restaurar "
                    "la MAC permanente.\n\n"
                    f"{exc}"
                ),
            )

            self.apply_mac_button.setEnabled(
                True
            )

            self.restore_mac_button.setEnabled(
                True
            )

            self.refresh_after_change(
                interface
            )

            return

        self.apply_mac_button.setEnabled(
            True
        )

        self.restore_mac_button.setEnabled(
            True
        )

        self.refresh_after_change(
            interface
        )

        QMessageBox.information(
            self,
            "RSC MacLab",
            (
                "MAC permanente restaurada correctamente.\n\n"
                f"Interfaz: {result.interface}\n"
                f"MAC actual: {result.current_mac}"
            ),
        )

    def generate_random(self):

        mac = generate_random_mac()

        self.new_mac.setText(
            mac
        )

        self.analyze_new_mac()

    def generate_same_vendor(self):

        current = self.current_mac()

        if not current:
            return

        try:
            mac = generate_same_oui(
                current
            )

        except ValueError as exc:
            QMessageBox.warning(
                self,
                "RSC MacLab",
                str(exc),
            )
            return

        self.new_mac.setText(
            mac
        )

        self.analyze_new_mac()

    def generate_vendor(self):

        vendor = (
            self.vendor_combo.currentText()
        )

        try:
            mac = generate_for_vendor(
                vendor
            )

        except ValueError as exc:
            QMessageBox.warning(
                self,
                "RSC MacLab",
                str(exc),
            )
            return

        self.new_mac.setText(
            mac
        )

        self.analyze_new_mac()

    def analyze_new_mac(self):

        mac = (
            self.new_mac.text()
            .strip()
        )

        if not mac:
            self.analysis_result.setText(
                "Debe indicar una dirección MAC."
            )
            return

        analysis = analyze_mac(
            mac
        )

        if not analysis.valid:
            self.analysis_result.setText(
                "La dirección MAC indicada no es válida."
            )
            return

        result = (
            f"MAC: {analysis.mac}\n"
            f"OUI: {analysis.oui or '-'}\n"
            f"Fabricante: {analysis.vendor}\n"
            f"I/G: {analysis.individual_group}\n"
            f"U/L: {analysis.universal_local}\n"
            f"Clasificación: {analysis.address_scope}"
        )

        self.analysis_result.setText(
            result
        )


def main():

    app = QApplication(
        sys.argv
    )

    app.setApplicationName(
        "RSC MacLab"
    )

    app.setStyle(
        "Fusion"
    )

    window = MainWindow()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()
