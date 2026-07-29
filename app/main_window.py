from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import DatabaseManager
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtGui import QBrush, QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.database import DatabaseManager
from app.services.ads_service import AdsManagementService
from app.utils.reporting import format_currency

CHART_BG = "#ffffff"
CHART_TEXT = "#172033"
MUTED_TEXT = "#667085"
GRID_COLOR = "#d8dee8"
ACCENT_COLORS = ["#0f766e", "#2563eb", "#b45309", "#be123c", "#7c3aed", "#047857", "#0369a1"]
WORKFLOW_COLORS = {
    "Tiếp nhận": "#64748b",
    "Lên chiến dịch": "#2563eb",
    "Đang chạy": "#0f766e",
    "Cảnh báo": "#be123c",
    "Nghiệm thu": "#7c3aed",
}

class ChartCanvas(FigureCanvasQTAgg):
    def __init__(self, height: int = 260) -> None:
        self.figure = Figure(figsize=(5, 3), tight_layout=True)
        self.figure.patch.set_facecolor(CHART_BG)
        self.axes = self.figure.add_subplot(111)
        super().__init__(self.figure)
        self.setMinimumHeight(height)

class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.project_root = Path(__file__).resolve().parent.parent
        self.style_path = self.project_root / "app" / "ui" / "styles.qss"
        self.logo_path = self.project_root / "app" / "ui" / "assets" / "tam-hoang-store-logo.png"
        self.db_path = self.project_root / "data" / "ads_service.db"
        self.export_dir = self.project_root / "exports"

        self.database = DatabaseManager(self.db_path)
        self.service = AdsManagementService(self.database)

        self.selected_client_id: int | None = None
        self.current_package_id: int | None = None
        self.current_profile: dict[str, Any] | None = None
        self.editing_contract_id: int | None = None
        self.workflow_labels: dict[str, QLabel] = {}

        self.allocation_canvas = ChartCanvas(260)
        self.score_canvas = ChartCanvas(220)

        self._build_ui()
        self._apply_styles()
        self._configure_logo()
        self._configure_tables()
        self._bind_signals()
        self._load_static_choices()
        self.load_clients()

        self.statusBar().showMessage("ADS Manager đã sẵn sàng.", 4000)

    def _build_ui(self) -> None:
        self.setWindowTitle("ADS Manager")
        self.resize(1440, 900)
        self.setMinimumSize(1180, 760)

        central = QWidget(self)
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(18, 18, 18, 14)
        root_layout.setSpacing(14)

        self.headerFrame = QFrame()
        self.headerFrame.setObjectName("topBar")
        header_layout = QHBoxLayout(self.headerFrame)
        header_layout.setContentsMargins(18, 14, 18, 14)
        header_layout.setSpacing(14)

        self.logoLabel = QLabel()
        self.logoLabel.setObjectName("logoMark")
        self.logoLabel.setFixedSize(54, 54)
        self.logoLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(self.logoLabel)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.lblAppTitle = QLabel("ADS Manager")
        self.lblAppTitle.setObjectName("appTitle")
        self.lblAppSubtitle = QLabel("Quản lý hồ sơ khách hàng, ví nội bộ, hợp đồng dịch vụ và hiệu suất đa nền tảng")
        self.lblAppSubtitle.setObjectName("appSubtitle")
        title_box.addWidget(self.lblAppTitle)
        title_box.addWidget(self.lblAppSubtitle)
        header_layout.addLayout(title_box, 1)

        self.btnClientsHome = QPushButton("Khách hàng")
        self.btnRefresh = QPushButton("Làm mới")
        self.btnManageServices = QPushButton("Quản lý dịch vụ")
        self.btnExportMonthly = QPushButton("Xuất báo cáo")
        header_layout.addWidget(self.btnClientsHome)
        header_layout.addWidget(self.btnRefresh)
        header_layout.addWidget(self.btnManageServices)
        header_layout.addWidget(self.btnExportMonthly)

        root_layout.addWidget(self.headerFrame)

        self.workspaceStack = QStackedWidget()
        root_layout.addWidget(self.workspaceStack, 1)

        self.clientWorkspace = QWidget()
        client_workspace_layout = QVBoxLayout(self.clientWorkspace)
        client_workspace_layout.setContentsMargins(0, 0, 0, 0)
        client_workspace_layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        client_workspace_layout.addWidget(splitter, 1)

        self.clientPanel = QFrame()
        self.clientPanel.setObjectName("sidePanel")
        client_layout = QVBoxLayout(self.clientPanel)
        client_layout.setContentsMargins(14, 14, 14, 14)
        client_layout.setSpacing(10)

        client_title = QLabel("Khách hàng")
        client_title.setObjectName("sectionTitle")
        client_layout.addWidget(client_title)

        self.txtClientSearch = QLineEdit()
        self.txtClientSearch.setPlaceholderText("Tìm theo tên, mã, công ty, điện thoại")
        client_layout.addWidget(self.txtClientSearch)

        self.cboClientStatusFilter = QComboBox()
        client_layout.addWidget(self.cboClientStatusFilter)

        self.clientList = QListWidget()
        self.clientList.setObjectName("clientList")
        self.clientList.setSpacing(8)
        self.clientList.setUniformItemSizes(False)
        client_layout.addWidget(self.clientList, 1)

        client_actions = QHBoxLayout()
        self.btnNewClient = QPushButton("Thêm khách")
        self.btnReloadClients = QPushButton("Tải lại")
        client_actions.addWidget(self.btnNewClient)
        client_actions.addWidget(self.btnReloadClients)
        client_layout.addLayout(client_actions)

        splitter.addWidget(self.clientPanel)

        self.detailStack = QStackedWidget()
        splitter.addWidget(self.detailStack)
        splitter.setSizes([340, 1060])

        self.emptyPage = self._build_empty_page()
        self.detailPage = self._build_detail_page()
        self.detailStack.addWidget(self.emptyPage)
        self.detailStack.addWidget(self.detailPage)

        self.serviceCatalogPage = self._build_service_catalog_page()
        self.workspaceStack.addWidget(self.clientWorkspace)
        self.workspaceStack.addWidget(self.serviceCatalogPage)

    def _build_empty_page(self) -> QWidget:
        page = QFrame()
        page.setObjectName("emptyState")
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel("Chưa chọn khách hàng")
        title.setObjectName("emptyTitle")
        subtitle = QLabel("Chọn một hồ sơ ở danh sách bên trái để xem vòng đời dịch vụ.")
        subtitle.setObjectName("emptySubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title, 0, Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignCenter)
        return page

    def _build_detail_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        page = QWidget()
        scroll.setWidget(page)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        self.profileHeader = QFrame()
        self.profileHeader.setObjectName("profileHeader")
        header = QHBoxLayout(self.profileHeader)
        header.setContentsMargins(18, 16, 18, 16)
        header.setSpacing(16)

        self.lblAvatar = QLabel()
        self.lblAvatar.setObjectName("avatarLarge")
        self.lblAvatar.setFixedSize(64, 64)
        self.lblAvatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(self.lblAvatar)

        identity = QVBoxLayout()
        identity.setSpacing(4)
        self.lblClientName = QLabel()
        self.lblClientName.setObjectName("clientName")
        self.lblClientCompany = QLabel()
        self.lblClientCompany.setObjectName("clientCompany")
        badge_row = QHBoxLayout()
        self.lblTier = QLabel()
        self.lblTier.setObjectName("tierBadge")
        self.lblStatus = QLabel()
        self.lblStatus.setObjectName("statusBadge")
        badge_row.addWidget(self.lblTier, 0, Qt.AlignmentFlag.AlignLeft)
        badge_row.addWidget(self.lblStatus, 0, Qt.AlignmentFlag.AlignLeft)
        badge_row.addStretch(1)
        identity.addWidget(self.lblClientName)
        identity.addWidget(self.lblClientCompany)
        identity.addLayout(badge_row)
        header.addLayout(identity, 1)

        self.btnEditClient = QPushButton("Sửa thông tin")
        self.btnDeleteClient = QPushButton("Xóa khách")
        self.btnDeleteClient.setObjectName("btnDanger")
        self.btnHeaderDeposit = QPushButton("Nạp ví")
        self.btnHeaderReport = QPushButton("Xuất hồ sơ")
        header.addWidget(self.btnEditClient)
        header.addWidget(self.btnDeleteClient)
        header.addWidget(self.btnHeaderDeposit)
        header.addWidget(self.btnHeaderReport)
        layout.addWidget(self.profileHeader)

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(12)
        metrics.setVerticalSpacing(12)
        self.cardBalance, self.lblBalance = self._metric_card("Số dư ví", "0 VNĐ")
        self.cardLifetime, self.lblLifetime = self._metric_card("Chi tiêu tích lũy", "0 VNĐ")
        self.cardCampaigns, self.lblCampaignCount = self._metric_card("Dịch vụ đã thuê", "0")
        self.cardActive, self.lblActiveCount = self._metric_card("Đang vận hành", "0")
        metrics.addWidget(self.cardBalance, 0, 0)
        metrics.addWidget(self.cardLifetime, 0, 1)
        metrics.addWidget(self.cardCampaigns, 0, 2)
        metrics.addWidget(self.cardActive, 0, 3)
        layout.addLayout(metrics)

        self.detailTabs = QTabWidget()
        self.detailTabs.setObjectName("detailTabs")
        self.detailTabs.addTab(self._build_overview_tab(), "Tổng quan")
        self.detailTabs.addTab(self._build_contract_tab(), "Hợp đồng dịch vụ")
        self.detailTabs.addTab(self._build_wallet_tab(), "Ví & báo cáo")
        layout.addWidget(self.detailTabs, 1)

        return scroll

    def _build_overview_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)

        progress_frame = QFrame()
        progress_frame.setObjectName("sectionBand")
        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setContentsMargins(14, 12, 14, 12)
        progress_layout.setSpacing(8)
        progress_header = QHBoxLayout()
        self.lblBudgetProgress = QLabel("Tiến độ tiêu tiền")
        self.lblBudgetProgress.setObjectName("sectionTitle")
        self.lblBudgetProgressValue = QLabel("0%")
        self.lblBudgetProgressValue.setObjectName("progressValue")
        progress_header.addWidget(self.lblBudgetProgress)
        progress_header.addStretch(1)
        progress_header.addWidget(self.lblBudgetProgressValue)
        progress_layout.addLayout(progress_header)
        self.progressBudget = QProgressBar()
        self.progressBudget.setRange(0, 100)
        self.progressBudget.setTextVisible(False)
        progress_layout.addWidget(self.progressBudget)
        layout.addWidget(progress_frame)

        workflow_frame = QFrame()
        workflow_frame.setObjectName("sectionBand")
        workflow_layout = QVBoxLayout(workflow_frame)
        workflow_layout.setContentsMargins(14, 12, 14, 12)
        workflow_layout.setSpacing(10)
        workflow_title = QLabel("Quy trình dịch vụ")
        workflow_title.setObjectName("sectionTitle")
        workflow_layout.addWidget(workflow_title)
        workflow_row = QHBoxLayout()
        workflow_row.setSpacing(8)
        for step in self.service.WORKFLOW_STEPS:
            label = QLabel()
            label.setObjectName("workflowPill")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setMinimumHeight(52)
            label.setWordWrap(True)
            workflow_row.addWidget(label)
            self.workflow_labels[step] = label
        workflow_layout.addLayout(workflow_row)
        layout.addWidget(workflow_frame)

        visual_grid = QGridLayout()
        visual_grid.setHorizontalSpacing(14)
        visual_grid.setVerticalSpacing(14)

        allocation_frame = QFrame()
        allocation_frame.setObjectName("sectionBand")
        allocation_layout = QVBoxLayout(allocation_frame)
        allocation_layout.setContentsMargins(14, 12, 14, 12)
        allocation_title = QLabel("Phân bổ ngân sách")
        allocation_title.setObjectName("sectionTitle")
        allocation_layout.addWidget(allocation_title)
        allocation_layout.addWidget(self.allocation_canvas)

        score_frame = QFrame()
        score_frame.setObjectName("sectionBand")
        score_layout = QVBoxLayout(score_frame)
        score_layout.setContentsMargins(14, 12, 14, 12)
        score_title = QLabel("Chỉ số hiệu quả")
        score_title.setObjectName("sectionTitle")
        score_layout.addWidget(score_title)
        score_layout.addWidget(self.score_canvas)

        suggestion_frame = QFrame()
        suggestion_frame.setObjectName("suggestionBand")
        suggestion_layout = QVBoxLayout(suggestion_frame)
        suggestion_layout.setContentsMargins(14, 12, 14, 12)
        suggestion_layout.setSpacing(8)
        suggestion_title = QLabel("Khuyến nghị hệ thống")
        suggestion_title.setObjectName("sectionTitle")
        self.lblSuggestionOne = QLabel()
        self.lblSuggestionTwo = QLabel()
        self.lblSuggestionThree = QLabel()
        self.lblSuggestionFour = QLabel()
        self.lblSuggestionFive = QLabel()
        for label in (self.lblSuggestionOne, self.lblSuggestionTwo, self.lblSuggestionThree, self.lblSuggestionFour, self.lblSuggestionFive):
            label.setObjectName("suggestionText")
            label.setWordWrap(True)
        suggestion_layout.addWidget(suggestion_title)
        suggestion_layout.addWidget(self.lblSuggestionOne)
        suggestion_layout.addWidget(self.lblSuggestionTwo)
        suggestion_layout.addWidget(self.lblSuggestionThree)
        suggestion_layout.addWidget(self.lblSuggestionFour)
        suggestion_layout.addWidget(self.lblSuggestionFive)

        visual_grid.addWidget(allocation_frame, 0, 0)
        visual_grid.addWidget(score_frame, 0, 1)
        visual_grid.addWidget(suggestion_frame, 1, 0, 1, 2)
        layout.addLayout(visual_grid)

        services_frame = QFrame()
        services_frame.setObjectName("sectionBand")
        services_layout = QVBoxLayout(services_frame)
        services_layout.setContentsMargins(14, 12, 14, 12)
        services_title = QLabel("Dịch vụ đang vận hành")
        services_title.setObjectName("sectionTitle")
        services_layout.addWidget(services_title)
        self.tblActiveServices = QTableWidget()
        services_layout.addWidget(self.tblActiveServices)
        layout.addWidget(services_frame)

        return tab

    def _build_contract_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)

        top = QSplitter(Qt.Orientation.Horizontal)
        top.setChildrenCollapsible(False)

        contract_box = QGroupBox("Tạo hợp đồng dịch vụ")
        contract_layout = QFormLayout(contract_box)
        contract_layout.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        contract_layout.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        contract_layout.setHorizontalSpacing(14)
        contract_layout.setVerticalSpacing(10)

        self.lblEditingContract = QLabel()
        self.lblEditingContract.setObjectName("editingLabel")
        self.lblEditingContract.setWordWrap(True)
        self.lblEditingContract.hide()

        self.cboPackage = QComboBox()
        self.spnContractBudget = self._money_spinbox()
        self.spnContractBudget.setValue(5_000_000)
        self.dateContractStart = QDateEdit()
        self.dateContractStart.setDisplayFormat("dd/MM/yyyy")
        self.dateContractStart.setCalendarPopup(True)
        self.dateContractStart.setDate(QDate.currentDate())
        self.dateContractEnd = QDateEdit()
        self.dateContractEnd.setDisplayFormat("dd/MM/yyyy")
        self.dateContractEnd.setCalendarPopup(True)
        self.dateContractEnd.setDate(QDate.currentDate().addDays(30))
        self.txtContractManager = QLineEdit()
        self.txtContractObjective = QPlainTextEdit()
        self.txtContractObjective.setFixedHeight(76)
        self.btnNewContract = QPushButton("Tạo hợp đồng mới")
        self.btnNewContract.hide()
        self.btnCreateContract = QPushButton("Tạo hợp đồng & trừ ví")

        contract_layout.addRow(self.lblEditingContract)
        contract_layout.addRow("Gói dịch vụ", self.cboPackage)
        contract_layout.addRow("Ngân sách", self.spnContractBudget)
        contract_layout.addRow("Ngày bắt đầu", self.dateContractStart)
        contract_layout.addRow("Ngày kết thúc", self.dateContractEnd)
        contract_layout.addRow("Phụ trách", self.txtContractManager)
        contract_layout.addRow("Mục tiêu/chỉ tiêu", self.txtContractObjective)
        contract_layout.addRow("", self.btnCreateContract)
        contract_layout.addRow("", self.btnNewContract)

        quote_box = QGroupBox("Báo giá tự động")
        quote_layout = QVBoxLayout(quote_box)
        quote_layout.setSpacing(8)
        self.lblPackageDescription = QLabel()
        self.lblPackageDescription.setWordWrap(True)
        self.lblPackageDescription.setObjectName("mutedText")
        self.lblQuoteFee = QLabel()
        self.lblQuoteFee.setObjectName("quoteLine")
        self.lblQuoteTotal = QLabel()
        self.lblQuoteTotal.setObjectName("quoteTotal")
        self.lblQuoteKpi = QLabel()
        self.lblQuoteKpi.setWordWrap(True)
        self.lblQuoteKpi.setObjectName("mutedText")
        quote_layout.addWidget(self.lblPackageDescription)
        quote_layout.addWidget(self.lblQuoteFee)
        quote_layout.addWidget(self.lblQuoteTotal)
        quote_layout.addWidget(self.lblQuoteKpi)
        quote_layout.addStretch(1)

        top.addWidget(contract_box)
        top.addWidget(quote_box)
        top.setSizes([560, 520])
        layout.addWidget(top)

        operations_frame = QFrame()
        operations_frame.setObjectName("sectionBand")
        operations_layout = QVBoxLayout(operations_frame)
        operations_layout.setContentsMargins(14, 12, 14, 12)
        operations_layout.setSpacing(10)
        title = QLabel("Quản lý quy trình và hiệu suất")
        title.setObjectName("sectionTitle")
        operations_layout.addWidget(title)

        self.tblServices = QTableWidget()
        operations_layout.addWidget(self.tblServices, 1)

        form_row = QGridLayout()
        form_row.setHorizontalSpacing(10)
        form_row.setVerticalSpacing(8)
        self.cboWorkflow = QComboBox()
        self.spnSpent = self._money_spinbox()
        self.spnCtr = QDoubleSpinBox()
        self.spnCtr.setRange(0, 100)
        self.spnCtr.setDecimals(2)
        self.spnCtr.setSuffix(" %")
        self.spnRoi = QDoubleSpinBox()
        self.spnRoi.setRange(-10, 100)
        self.spnRoi.setDecimals(2)
        self.spnRoi.setSuffix(" x")
        self.spnCpc = self._money_spinbox()
        self.spnCpc.setSingleStep(500)
        self.dateServiceEnd = QDateEdit()
        self.dateServiceEnd.setDisplayFormat("dd/MM/yyyy")
        self.dateServiceEnd.setCalendarPopup(True)
        self.btnUpdateInfo = QPushButton("Cập nhật thông tin")

        form_row.addWidget(QLabel("Quy trình"), 0, 0)
        form_row.addWidget(self.cboWorkflow, 1, 0)
        form_row.addWidget(QLabel("Đã chi"), 0, 1)
        form_row.addWidget(self.spnSpent, 1, 1)
        form_row.addWidget(QLabel("Tỷ lệ nhấp"), 0, 2)
        form_row.addWidget(self.spnCtr, 1, 2)
        form_row.addWidget(QLabel("Lợi tức"), 0, 3)
        form_row.addWidget(self.spnRoi, 1, 3)
        form_row.addWidget(QLabel("Giá mỗi nhấp"), 0, 4)
        form_row.addWidget(self.spnCpc, 1, 4)
        form_row.addWidget(QLabel("Ngày kết thúc"), 0, 5)
        form_row.addWidget(self.dateServiceEnd, 1, 5)
        self.btnDeleteContract = QPushButton("Xóa hợp đồng")
        self.btnDeleteContract.setObjectName("btnDeleteContract")
        form_row.addWidget(self.btnUpdateInfo, 1, 6)
        form_row.addWidget(self.btnDeleteContract, 1, 7)
        operations_layout.addLayout(form_row)
        layout.addWidget(operations_frame, 1)

        return tab

    def _build_service_catalog_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        page = QWidget()
        scroll.setWidget(page)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        header_frame = QFrame()
        header_frame.setObjectName("profileHeader")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(18, 16, 18, 16)
        header_layout.setSpacing(4)
        title = QLabel("Quản lý danh mục gói dịch vụ")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Cấu hình gói cơ bản, gói chuyên nghiệp hoặc gói riêng: kênh chạy, phí quản lý, ngân sách tối đa, thời lượng và chỉ tiêu cam kết.")
        subtitle.setObjectName("appSubtitle")
        subtitle.setWordWrap(True)
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        layout.addWidget(header_frame)

        catalog_frame = QFrame()
        catalog_frame.setObjectName("sectionBand")
        catalog_layout = QVBoxLayout(catalog_frame)
        catalog_layout.setContentsMargins(14, 12, 14, 12)
        catalog_layout.setSpacing(10)

        catalog_toolbar = QHBoxLayout()
        catalog_title = QLabel("Danh mục gói dịch vụ")
        catalog_title.setObjectName("sectionTitle")
        self.lblPackageCatalogSummary = QLabel()
        self.lblPackageCatalogSummary.setObjectName("mutedText")
        catalog_toolbar.addWidget(catalog_title)
        catalog_toolbar.addStretch(1)
        catalog_toolbar.addWidget(self.lblPackageCatalogSummary)
        catalog_layout.addLayout(catalog_toolbar)

        catalog_splitter = QSplitter(Qt.Orientation.Horizontal)
        catalog_splitter.setChildrenCollapsible(False)
        self.tblPackageCatalog = QTableWidget()
        catalog_splitter.addWidget(self.tblPackageCatalog)

        package_form = QWidget()
        package_form_layout = QFormLayout(package_form)
        package_form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        package_form_layout.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        package_form_layout.setHorizontalSpacing(12)
        package_form_layout.setVerticalSpacing(8)

        self.txtPackageName = QLineEdit()
        self.txtPackageName.setPlaceholderText("Ví dụ: Cơ bản, Chuyên nghiệp")
        self.cboPackagePlatformManage = QComboBox()
        self.txtPackageChannels = QLineEdit()
        self.txtPackageChannels.setPlaceholderText("Ví dụ: Facebook + Google")
        self.spnPackageFeePercent = QDoubleSpinBox()
        self.spnPackageFeePercent.setRange(0, 100)
        self.spnPackageFeePercent.setDecimals(2)
        self.spnPackageFeePercent.setSuffix(" %")
        self.spnPackageMaxBudget = self._money_spinbox()
        self.spnPackagePrice = self._money_spinbox()
        self.spnPackageDuration = QSpinBox()
        self.spnPackageDuration.setRange(1, 365)
        self.spnPackageDuration.setSuffix(" ngày")
        self.chkPackageWeeklyReport = QCheckBox("Báo cáo theo tuần")
        self.chkPackageActive = QCheckBox("Đang kích hoạt")
        self.txtPackageDescription = QPlainTextEdit()
        self.txtPackageDescription.setFixedHeight(76)
        self.txtPackageKpi = QPlainTextEdit()
        self.txtPackageKpi.setFixedHeight(82)
        self.btnNewPackage = QPushButton("Gói mới")
        self.btnSavePackage = QPushButton("Lưu gói")
        self.btnDeletePackage = QPushButton("Xóa gói")

        package_form_layout.addRow("Tên gói", self.txtPackageName)
        package_form_layout.addRow("Nền tảng chính", self.cboPackagePlatformManage)
        package_form_layout.addRow("Kênh áp dụng", self.txtPackageChannels)
        package_form_layout.addRow("Phí quản lý", self.spnPackageFeePercent)
        package_form_layout.addRow("Ngân sách tối đa", self.spnPackageMaxBudget)
        package_form_layout.addRow("Giá cố định", self.spnPackagePrice)
        package_form_layout.addRow("Thời lượng", self.spnPackageDuration)
        package_form_layout.addRow("", self.chkPackageWeeklyReport)
        package_form_layout.addRow("", self.chkPackageActive)
        package_form_layout.addRow("Mô tả", self.txtPackageDescription)
        package_form_layout.addRow("Chỉ tiêu cam kết", self.txtPackageKpi)

        package_buttons = QHBoxLayout()
        package_buttons.addWidget(self.btnNewPackage)
        package_buttons.addWidget(self.btnSavePackage)
        package_buttons.addWidget(self.btnDeletePackage)
        package_form_layout.addRow("", package_buttons)

        catalog_splitter.addWidget(package_form)
        catalog_splitter.setSizes([820, 470])
        catalog_layout.addWidget(catalog_splitter, 1)
        layout.addWidget(catalog_frame, 1)

        return scroll

    def _build_wallet_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)

        wallet_box = QGroupBox("Ví nội bộ")
        wallet_layout = QGridLayout(wallet_box)
        wallet_layout.setHorizontalSpacing(10)
        wallet_layout.setVerticalSpacing(8)
        self.spnDepositAmount = self._money_spinbox()
        self.spnDepositAmount.setValue(5_000_000)
        self.txtDepositNote = QLineEdit()
        self.txtDepositNote.setPlaceholderText("Ghi chú giao dịch")
        self.btnDeposit = QPushButton("Nạp tiền")
        wallet_layout.addWidget(QLabel("Số tiền"), 0, 0)
        wallet_layout.addWidget(self.spnDepositAmount, 1, 0)
        wallet_layout.addWidget(QLabel("Ghi chú"), 0, 1)
        wallet_layout.addWidget(self.txtDepositNote, 1, 1)
        wallet_layout.addWidget(self.btnDeposit, 1, 2)
        layout.addWidget(wallet_box)

        earnings_box = QGroupBox("Thu hoạch & Rút tiền")
        earnings_layout = QGridLayout(earnings_box)
        earnings_layout.setHorizontalSpacing(10)
        earnings_layout.setVerticalSpacing(8)
        self.lblPendingEarnings = QLabel("0 VNĐ")
        self.lblPendingEarnings.setObjectName("metricValue")
        self.lblPendingEarnings.setStyleSheet("color: #047857;")
        self.lblWithdrawnEarnings = QLabel("0 VNĐ")
        self.lblWithdrawnEarnings.setObjectName("metricValue")
        self.btnWithdrawEarnings = QPushButton("Rút toàn bộ thu hoạch")
        self.btnWithdrawEarnings.setObjectName("btnWithdraw")
        earnings_layout.addWidget(QLabel("Thu hoạch chờ rút:"), 0, 0)
        earnings_layout.addWidget(self.lblPendingEarnings, 0, 1)
        earnings_layout.addWidget(QLabel("Đã rút:"), 0, 2)
        earnings_layout.addWidget(self.lblWithdrawnEarnings, 0, 3)
        earnings_layout.addWidget(self.btnWithdrawEarnings, 0, 4)
        layout.addWidget(earnings_box)

        report_box = QGroupBox("Báo cáo tháng")
        report_layout = QGridLayout(report_box)
        report_layout.setHorizontalSpacing(10)
        self.spnReportMonth = QSpinBox()
        self.spnReportMonth.setRange(1, 12)
        self.spnReportMonth.setValue(date.today().month)
        self.spnReportYear = QSpinBox()
        self.spnReportYear.setRange(2020, 2100)
        self.spnReportYear.setValue(date.today().year)
        self.btnExportReport = QPushButton("Xuất bảng tính")
        report_layout.addWidget(QLabel("Tháng"), 0, 0)
        report_layout.addWidget(self.spnReportMonth, 1, 0)
        report_layout.addWidget(QLabel("Năm"), 0, 1)
        report_layout.addWidget(self.spnReportYear, 1, 1)
        report_layout.addWidget(self.btnExportReport, 1, 2)
        layout.addWidget(report_box)

        history_frame = QFrame()
        history_frame.setObjectName("sectionBand")
        history_layout = QVBoxLayout(history_frame)
        history_layout.setContentsMargins(14, 12, 14, 12)
        title = QLabel("Lịch sử ví")
        title.setObjectName("sectionTitle")
        history_layout.addWidget(title)
        self.tblWalletHistory = QTableWidget()
        history_layout.addWidget(self.tblWalletHistory)
        layout.addWidget(history_frame, 1)

        return tab

    def _metric_card(self, caption: str, value: str) -> tuple[QFrame, QLabel]:
        frame = QFrame()
        frame.setObjectName("metricCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)
        caption_label = QLabel(caption)
        caption_label.setObjectName("metricCaption")
        value_label = QLabel(value)
        value_label.setObjectName("metricValue")
        value_label.setWordWrap(True)
        layout.addWidget(caption_label)
        layout.addWidget(value_label)
        return frame, value_label

    def _money_spinbox(self) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(0, 999_999_999_999)
        spin.setDecimals(0)
        spin.setSingleStep(500_000)
        spin.setSuffix(" VNĐ")
        spin.setAlignment(Qt.AlignmentFlag.AlignLeft)
        return spin

    def _apply_styles(self) -> None:
        if self.style_path.exists():
            self.setStyleSheet(self.style_path.read_text(encoding="utf-8"))

    def _configure_logo(self) -> None:
        if self.logo_path.exists():
            pixmap = QPixmap(str(self.logo_path))
            if not pixmap.isNull():
                self.logoLabel.setPixmap(
                    pixmap.scaled(
                        50,
                        50,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                self.setWindowIcon(QIcon(pixmap))
                return
        self.logoLabel.setText("QL")

    def _configure_tables(self) -> None:
        self._setup_table(
            self.tblActiveServices,
            ["Mã nội bộ", "Mã", "Dịch vụ", "Gói", "Quy trình", "Tiến độ", "Tỷ lệ nhấp", "Lợi tức", "Giá mỗi nhấp", "Điểm", "Cảnh báo", "Ngày kết thúc"],
        )
        self._setup_table(
            self.tblServices,
            ["Mã nội bộ", "Mã", "Dịch vụ", "Nền tảng", "Quy trình", "Ngân sách", "Đã chi", "Tỷ lệ nhấp", "Lợi tức", "Giá mỗi nhấp", "Điểm", "Ngày kết thúc"],
        )
        self._setup_table(
            self.tblPackageCatalog,
            ["Mã nội bộ", "Gói", "Nền tảng", "Kênh", "Phí", "Ngân sách tối đa", "Thời lượng", "Báo cáo", "Trạng thái"],
        )
        self._setup_table(
            self.tblWalletHistory,
            ["Ngày", "Mã GD", "Loại", "Danh mục", "Số tiền", "Phương thức", "Thanh toán", "Ghi chú"],
            hide_first_column=False,
        )
        self.tblActiveServices.setColumnHidden(0, True)
        self.tblServices.setColumnHidden(0, True)
        self.tblPackageCatalog.setColumnHidden(0, True)

    def _setup_table(self, table: QTableWidget, headers: list[str], hide_first_column: bool = True) -> None:
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(False)
        table.setWordWrap(False)
        table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        header = table.horizontalHeader()
        header.setStretchLastSection(True)
        for index in range(len(headers)):
            header.setSectionResizeMode(index, QHeaderView.ResizeMode.Stretch)
        if hide_first_column and headers:
            table.setColumnHidden(0, True)

    def _bind_signals(self) -> None:
        self.btnClientsHome.clicked.connect(self.show_customer_management)
        self.btnRefresh.clicked.connect(self.refresh_current_view)
        self.btnManageServices.clicked.connect(self.show_service_management)
        self.btnReloadClients.clicked.connect(self.load_clients)
        self.txtClientSearch.textChanged.connect(self.load_clients)
        self.cboClientStatusFilter.currentIndexChanged.connect(self.load_clients)
        self.clientList.currentItemChanged.connect(self.on_client_selected)
        self.btnNewClient.clicked.connect(self.open_new_client_dialog)

        self.btnEditClient.clicked.connect(self.edit_client_dialog)
        self.btnDeleteClient.clicked.connect(self.delete_client)
        self.btnHeaderDeposit.clicked.connect(lambda: self.detailTabs.setCurrentIndex(2))
        self.btnHeaderReport.clicked.connect(self.export_client_snapshot)
        self.btnExportMonthly.clicked.connect(self.export_report)
        self.btnExportReport.clicked.connect(self.export_report)
        self.btnDeposit.clicked.connect(self.deposit_wallet)
        self.btnWithdrawEarnings.clicked.connect(self.withdraw_earnings)

        self.cboPackage.currentIndexChanged.connect(self.update_quote)
        self.spnContractBudget.valueChanged.connect(self.update_quote)
        self.dateContractStart.dateChanged.connect(self._update_contract_end_date)
        self.btnNewContract.clicked.connect(self.clear_contract_form)
        self.btnCreateContract.clicked.connect(self.create_contract)

        self.tblPackageCatalog.itemSelectionChanged.connect(self.on_package_catalog_selected)
        self.btnNewPackage.clicked.connect(self.clear_package_form)
        self.btnSavePackage.clicked.connect(self.save_package)
        self.btnDeletePackage.clicked.connect(self.delete_package)

        self.tblServices.itemSelectionChanged.connect(self.on_service_selected)
        self.tblActiveServices.itemSelectionChanged.connect(self.on_active_service_selected)
        self.btnUpdateInfo.clicked.connect(self.update_info)
        self.btnDeleteContract.clicked.connect(self.delete_contract)

    def _load_static_choices(self) -> None:
        refs = self.service.get_reference_data()
        self.cboClientStatusFilter.clear()
        self.cboClientStatusFilter.addItems(["Tất cả", *refs["customer_statuses"]])
        self.cboWorkflow.clear()
        self.cboWorkflow.addItems(refs["workflow_steps"])
        self.cboPackagePlatformManage.clear()
        self.cboPackagePlatformManage.addItems(refs["platforms"])
        self.clear_package_form()
        self.load_package_catalog()
        self.reload_package_choices()

    def reload_package_choices(self) -> None:
        current = self.cboPackage.currentData()
        self.cboPackage.blockSignals(True)
        self.cboPackage.clear()
        for package in self.service.active_service_packages():
            label = f"{package['name']} - {package['channels']} ({package['management_fee_percent']:.0f}%)"
            self.cboPackage.addItem(label, package["id"])
        self._set_combo_data(self.cboPackage, current)
        self.cboPackage.blockSignals(False)
        self.update_quote()

    def load_package_catalog(self) -> None:
        rows = self.service.list_service_packages()
        selected_id = self.current_package_id
        active_count = sum(1 for package in rows if package["is_active"])
        self.lblPackageCatalogSummary.setText(f"{len(rows)} gói | {active_count} đang kích hoạt")

        self.tblPackageCatalog.blockSignals(True)
        self.tblPackageCatalog.setRowCount(len(rows))
        for row_index, package in enumerate(rows):
            values = [
                package["id"],
                package["name"],
                package["platform"],
                package["channels"],
                f"{package['management_fee_percent']:.2f}%",
                format_currency(package["max_budget"]),
                f"{package['duration_days']} ngày",
                "Có" if package["weekly_report"] else "Không",
                "Kích hoạt" if package["is_active"] else "Tạm tắt",
            ]
            for col_index, value in enumerate(values):
                item = self._make_item(value, align_right=col_index in {4, 5, 6})
                if not package["is_active"]:
                    item.setForeground(QBrush(QColor("#667085")))
                self.tblPackageCatalog.setItem(row_index, col_index, item)
        self.tblPackageCatalog.blockSignals(False)
        self.tblPackageCatalog.resizeRowsToContents()

        if selected_id:
            for row in range(self.tblPackageCatalog.rowCount()):
                item = self.tblPackageCatalog.item(row, 0)
                if item and int(item.text()) == selected_id:
                    self.tblPackageCatalog.selectRow(row)
                    return

    def clear_package_form(self) -> None:
        self.current_package_id = None
        self.tblPackageCatalog.blockSignals(True)
        self.tblPackageCatalog.clearSelection()
        self.tblPackageCatalog.blockSignals(False)
        self.txtPackageName.clear()
        self._set_combo_text(self.cboPackagePlatformManage, "Facebook")
        self.txtPackageChannels.clear()
        self.spnPackageFeePercent.setValue(15)
        self.spnPackageMaxBudget.setValue(5_000_000)
        self.spnPackagePrice.setValue(0)
        self.spnPackageDuration.setValue(30)
        self.chkPackageWeeklyReport.setChecked(False)
        self.chkPackageActive.setChecked(True)
        self.txtPackageDescription.clear()
        self.txtPackageKpi.setPlainText("Theo dõi tỷ lệ nhấp, lợi tức, giá mỗi nhấp và cảnh báo ngân sách theo từng khách hàng.")

    def on_package_catalog_selected(self) -> None:
        package_id = self._selected_package_id()
        if package_id is None:
            return
        package = self.service.get_service_package(package_id)
        if not package:
            return

        self.current_package_id = package_id
        self.txtPackageName.setText(package["name"])
        self._set_combo_text(self.cboPackagePlatformManage, package["platform"])
        self.txtPackageChannels.setText(package["channels"])
        self.spnPackageFeePercent.setValue(package["management_fee_percent"])
        self.spnPackageMaxBudget.setValue(package["max_budget"])
        self.spnPackagePrice.setValue(package["price"])
        self.spnPackageDuration.setValue(package["duration_days"])
        self.chkPackageWeeklyReport.setChecked(package["weekly_report"])
        self.chkPackageActive.setChecked(package["is_active"])
        self.txtPackageDescription.setPlainText(package.get("description", ""))
        self.txtPackageKpi.setPlainText(package.get("kpi_commitment", ""))

    def save_package(self) -> None:
        name = self.txtPackageName.text().strip()
        if not name:
            self._message("Thiếu dữ liệu", "Tên gói dịch vụ không được để trống.", QMessageBox.Icon.Warning)
            return

        platform = self.cboPackagePlatformManage.currentText()
        try:
            saved_id = self.service.save_service_package(
                {
                    "id": self.current_package_id,
                    "name": name,
                    "platform": platform,
                    "channels": self.txtPackageChannels.text().strip() or platform,
                    "description": self.txtPackageDescription.toPlainText().strip(),
                    "price": self.spnPackagePrice.value(),
                    "duration_days": self.spnPackageDuration.value(),
                    "management_fee_percent": self.spnPackageFeePercent.value(),
                    "max_budget": self.spnPackageMaxBudget.value(),
                    "weekly_report": self.chkPackageWeeklyReport.isChecked(),
                    "kpi_commitment": self.txtPackageKpi.toPlainText().strip(),
                    "is_active": self.chkPackageActive.isChecked(),
                }
            )
        except ValueError as error:
            self._message("Không thể lưu gói", str(error), QMessageBox.Icon.Warning)
            return

        self.current_package_id = saved_id
        self.load_package_catalog()
        self.reload_package_choices()
        self.statusBar().showMessage("Đã lưu gói dịch vụ.", 3000)

    def delete_package(self) -> None:
        package_id = self._selected_package_id() or self.current_package_id
        if package_id is None:
            self._message("Chưa chọn gói", "Vui lòng chọn một gói dịch vụ để xóa.", QMessageBox.Icon.Warning)
            return
        if not self._confirm("Xác nhận xóa", "Bạn có chắc muốn xóa gói dịch vụ này?"):
            return

        try:
            self.service.delete_service_package(package_id)
        except ValueError as error:
            self._message("Không thể xóa gói", str(error), QMessageBox.Icon.Warning)
            return

        self.clear_package_form()
        self.load_package_catalog()
        self.reload_package_choices()
        self.statusBar().showMessage("Đã xóa gói dịch vụ.", 3000)

    def show_service_management(self) -> None:
        self.workspaceStack.setCurrentWidget(self.serviceCatalogPage)
        self.load_package_catalog()
        self.tblPackageCatalog.setFocus()

    def show_customer_management(self) -> None:
        self.workspaceStack.setCurrentWidget(self.clientWorkspace)
        if self.selected_client_id:
            self.load_profile(self.selected_client_id)

    def load_clients(self) -> None:
        previous_id = self.selected_client_id
        rows = self.service.list_client_profiles(
            self.txtClientSearch.text().strip(),
            self.cboClientStatusFilter.currentText() if self.cboClientStatusFilter.count() else "Tất cả",
        )
        self.clientList.blockSignals(True)
        self.clientList.clear()
        for client in rows:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, client["id"])
            widget = self._client_list_widget(client)
            item.setSizeHint(widget.sizeHint())
            self.clientList.addItem(item)
            self.clientList.setItemWidget(item, widget)
            if previous_id and client["id"] == previous_id:
                self.clientList.setCurrentItem(item)
        self.clientList.blockSignals(False)

        if self.clientList.count() == 0:
            self.selected_client_id = None
            self.current_profile = None
            self.detailStack.setCurrentWidget(self.emptyPage)
            return

        if self.clientList.currentRow() < 0:
            self.clientList.setCurrentRow(0)
        self.on_client_selected(self.clientList.currentItem())

    def _client_list_widget(self, client: dict[str, Any]) -> QWidget:
        widget = QWidget()
        widget.setObjectName("clientListItem")
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        avatar = QLabel(self._initials(client["name"]))
        avatar.setObjectName("avatarSmall")
        avatar.setFixedSize(40, 40)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet(f"background: {client['avatar_color']}; color: white; border-radius: 20px;")
        layout.addWidget(avatar)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        name = QLabel(client["name"])
        name.setObjectName("clientItemName")
        company = QLabel(client.get("company") or client["code"])
        company.setObjectName("clientItemMeta")
        text_box.addWidget(name)
        text_box.addWidget(company)
        layout.addLayout(text_box, 1)

        side = QVBoxLayout()
        side.setSpacing(2)
        tier = QLabel(client["tier"])
        tier.setObjectName("clientTier")
        tier.setStyleSheet(self._tier_style(client["tier"]))
        balance = QLabel(format_currency(client["internal_balance"]))
        balance.setObjectName("clientBalance")
        balance.setAlignment(Qt.AlignmentFlag.AlignRight)
        side.addWidget(tier, 0, Qt.AlignmentFlag.AlignRight)
        side.addWidget(balance)
        layout.addLayout(side)
        return widget

    def on_client_selected(self, current: QListWidgetItem | None, previous: QListWidgetItem | None = None) -> None:
        if current is None:
            return
        client_id = current.data(Qt.ItemDataRole.UserRole)
        if client_id is None:
            return
        self.selected_client_id = int(client_id)
        self.load_profile(self.selected_client_id)

    def load_profile(self, client_id: int) -> None:
        self.current_profile = self.service.get_client_profile(client_id)
        client = self.current_profile["client"]
        campaigns = self.current_profile["campaigns"]

        self.detailStack.setCurrentWidget(self.detailPage)
        self.lblAvatar.setText(self._initials(client["name"]))
        self.lblAvatar.setStyleSheet(
            f"background: {client['avatar_color']}; color: white; border-radius: 32px;"
        )
        self.lblClientName.setText(client["name"])
        company_bits = [client.get("company") or "Khách hàng cá nhân", client.get("phone") or "", client.get("email") or ""]
        self.lblClientCompany.setText(" | ".join(bit for bit in company_bits if bit))
        self.lblTier.setText(f"Hạng {client['tier']} - giảm {client['discount_percent']}%")
        self.lblTier.setStyleSheet(self._tier_style(client["tier"]))
        self.lblStatus.setText(client["status"])

        self.lblBalance.setText(format_currency(client["internal_balance"]))
        self.lblLifetime.setText(format_currency(client["total_revenue"]))
        self.lblCampaignCount.setText(str(client["campaign_count"]))
        self.lblActiveCount.setText(str(client["active_campaigns"]))

        self._update_budget_progress(client)
        self._update_workflow_counts(campaigns)
        self._update_suggestions(self.current_profile["suggestions"])
        self._fill_campaign_table(self.tblActiveServices, [row for row in campaigns if row["workflow_step"] in {"Đang chạy", "Cảnh báo"}], True)
        self._fill_campaign_table(self.tblServices, campaigns, False)
        self._update_earnings_display(self.current_profile.get("earnings", {}))
        self._fill_wallet_history(self.current_profile["wallet_history"])
        self._plot_allocation(self.current_profile["platform_distribution"])
        self._plot_scores(campaigns)
        self.update_quote()

    def refresh_current_view(self) -> None:
        self.load_package_catalog()
        self.reload_package_choices()
        if self.workspaceStack.currentWidget() == self.serviceCatalogPage:
            self.statusBar().showMessage("Đã làm mới danh mục gói dịch vụ.", 3000)
            return

        self.load_clients()
        if self.selected_client_id:
            self.load_profile(self.selected_client_id)
        self.statusBar().showMessage("Đã làm mới dữ liệu.", 3000)

    def _update_budget_progress(self, client: dict[str, Any]) -> None:
        total_budget = float(client["total_budget"] or 0)
        total_spent = float(client["total_spent"] or 0)
        percent = min(round(total_spent * 100 / total_budget), 100) if total_budget else 0
        self.progressBudget.setValue(int(percent))
        self.lblBudgetProgressValue.setText(
            f"{percent}% | {format_currency(total_spent)} / {format_currency(total_budget)}"
        )

    def _update_workflow_counts(self, campaigns: list[dict[str, Any]]) -> None:
        counts = {step: 0 for step in self.service.WORKFLOW_STEPS}
        for campaign in campaigns:
            counts[campaign["workflow_step"]] = counts.get(campaign["workflow_step"], 0) + 1
        for step, label in self.workflow_labels.items():
            count = counts.get(step, 0)
            label.setText(f"{step}\n{count}")
            color = WORKFLOW_COLORS.get(step, "#64748b")
            if count:
                label.setStyleSheet(f"background: {color}; color: white; border-color: {color};")
            else:
                label.setStyleSheet("")

    def _update_earnings_display(self, earnings: dict[str, Any]) -> None:
        self.lblPendingEarnings.setText(format_currency(earnings.get("pending_amount", 0)))
        self.lblWithdrawnEarnings.setText(format_currency(earnings.get("withdrawn_amount", 0)))
        has_pending = earnings.get("pending_count", 0) > 0
        self.btnWithdrawEarnings.setEnabled(has_pending)

    def _update_suggestions(self, suggestions: list[str]) -> None:
        labels = [self.lblSuggestionOne, self.lblSuggestionTwo, self.lblSuggestionThree, self.lblSuggestionFour, self.lblSuggestionFive]
        for index, label in enumerate(labels):
            if index < len(suggestions):
                label.setText(f"{index + 1}. {suggestions[index]}")
                label.show()
            else:
                label.hide()

    def _fill_campaign_table(self, table: QTableWidget, rows: list[dict[str, Any]], compact: bool) -> None:
        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            if compact:
                values = [
                    row["id"],
                    row["code"],
                    row["name"],
                    row.get("package_name", ""),
                    row["workflow_step"],
                    f"{row['budget_usage']:.1f}%",
                    f"{row['ctr']:.2f}%",
                    f"{row['roi']:.2f}x",
                    format_currency(row["cpc"]),
                    f"{row['efficiency_score']:.2f}",
                    row.get("alert_reason", ""),
                    row.get("end_date", ""),
                ]
                right_columns = {5, 6, 7, 8, 9}
            else:
                values = [
                    row["id"],
                    row["code"],
                    row["name"],
                    row["platform"],
                    row["workflow_step"],
                    format_currency(row["budget"]),
                    format_currency(row["spent"]),
                    f"{row['ctr']:.2f}%",
                    f"{row['roi']:.2f}x",
                    format_currency(row["cpc"]),
                    f"{row['efficiency_score']:.2f}",
                    row.get("end_date", ""),
                ]
                right_columns = {5, 6, 7, 8, 9, 10}
            for col_index, value in enumerate(values):
                item = self._make_item(value, align_right=col_index in right_columns)
                if row["workflow_step"] == "Cảnh báo":
                    item.setBackground(QBrush(QColor("#fff1f2")))
                    if col_index == 4:
                        item.setForeground(QBrush(QColor("#be123c")))
                table.setItem(row_index, col_index, item)
        table.resizeRowsToContents()

    def _fill_wallet_history(self, rows: list[dict[str, Any]]) -> None:
        self.tblWalletHistory.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            values = [
                row["transaction_date"],
                row["code"],
                row["type"],
                row["category"],
                format_currency(row["amount"]),
                row["payment_method"],
                row["payment_status"],
                row.get("note", ""),
            ]
            for col_index, value in enumerate(values):
                item = self._make_item(value, align_right=col_index == 4)
                if row["type"] == "Thu":
                    item.setForeground(QBrush(QColor("#047857")))
                elif row["type"] == "Chi":
                    item.setForeground(QBrush(QColor("#be123c")))
                self.tblWalletHistory.setItem(row_index, col_index, item)
        self.tblWalletHistory.resizeRowsToContents()

    def _plot_allocation(self, rows: list[dict[str, Any]]) -> None:
        axes = self.allocation_canvas.axes
        axes.clear()
        axes.set_facecolor(CHART_BG)
        if not rows:
            axes.text(0.5, 0.5, "Chưa có ngân sách", ha="center", va="center", color=MUTED_TEXT)
            axes.set_xticks([])
            axes.set_yticks([])
            self.allocation_canvas.draw_idle()
            return

        labels = [f"{row['platform']}\n{row['percent']}%" for row in rows]
        amounts = [row["amount"] for row in rows]
        colors = [ACCENT_COLORS[index % len(ACCENT_COLORS)] for index in range(len(rows))]
        axes.pie(amounts, labels=labels, colors=colors, startangle=90, textprops={"color": CHART_TEXT, "fontsize": 9})
        axes.axis("equal")
        self.allocation_canvas.draw_idle()

    def _plot_scores(self, campaigns: list[dict[str, Any]]) -> None:
        axes = self.score_canvas.axes
        axes.clear()
        axes.set_facecolor(CHART_BG)
        if not campaigns:
            axes.text(0.5, 0.5, "Chưa có chỉ số", ha="center", va="center", color=MUTED_TEXT)
            axes.set_xticks([])
            axes.set_yticks([])
            self.score_canvas.draw_idle()
            return

        rows = sorted(campaigns, key=lambda item: item["efficiency_score"], reverse=True)[:6]
        labels = [row["platform"][:14] for row in rows]
        scores = [row["efficiency_score"] for row in rows]
        colors = [WORKFLOW_COLORS.get(row["workflow_step"], "#2563eb") for row in rows]
        axes.bar(labels, scores, color=colors, alpha=0.9)
        axes.axhline(0, color=GRID_COLOR, linewidth=1)
        axes.grid(axis="y", color=GRID_COLOR, alpha=0.6)
        axes.tick_params(axis="x", labelrotation=20, colors=CHART_TEXT)
        axes.tick_params(axis="y", colors=CHART_TEXT)
        for spine in axes.spines.values():
            spine.set_color(GRID_COLOR)
        self.score_canvas.draw_idle()

    def _update_contract_end_date(self) -> None:
        package_id = self.cboPackage.currentData()
        if package_id is None:
            return
        package = self.service.get_service_package(int(package_id))
        if not package:
            return
        start = self.dateContractStart.date().toPyDate()
        from datetime import timedelta
        end = start + timedelta(days=int(package["duration_days"]))
        self.dateContractEnd.setDate(QDate(end.year, end.month, end.day))

    def update_quote(self) -> None:
        if not self.selected_client_id or not self.current_profile or self.cboPackage.currentData() is None:
            return
        self._update_contract_end_date()
        client = self.current_profile["client"]
        try:
            quote = self.service.calculate_service_quote(
                int(self.cboPackage.currentData()),
                self.spnContractBudget.value(),
                client["total_revenue"],
            )
        except ValueError as error:
            self.lblPackageDescription.setText(str(error))
            self.lblQuoteFee.clear()
            self.lblQuoteTotal.clear()
            self.lblQuoteKpi.clear()
            return

        package = quote["package"]
        self.lblPackageDescription.setText(
            f"{package['description']}\nKênh: {package['channels']} | Thời lượng: {package['duration_days']} ngày"
        )
        self.lblQuoteFee.setText(
            f"Phí quản lý: {quote['fee_percent']:.0f}% = {format_currency(quote['management_fee'])} "
            f"(hạng {quote['tier']['name']} giảm {quote['tier']['discount_percent']}%)"
        )
        total_text = f"Tổng cần trừ ví: {format_currency(quote['total_required'])}"
        if client["internal_balance"] < quote["total_required"]:
            total_text += f" | Thiếu {format_currency(quote['total_required'] - client['internal_balance'])}"
            self.lblQuoteTotal.setStyleSheet("color: #be123c;")
        else:
            self.lblQuoteTotal.setStyleSheet("")
        self.lblQuoteTotal.setText(total_text)
        self.lblQuoteKpi.setText(f"Chỉ tiêu cam kết: {quote['kpi_commitment']}")
        if not self.txtContractObjective.toPlainText().strip():
            self.txtContractObjective.setPlainText(quote["kpi_commitment"])

    def clear_contract_form(self) -> None:
        self.editing_contract_id = None
        self.lblEditingContract.hide()
        self.btnNewContract.hide()
        self.btnCreateContract.setText("Tạo hợp đồng & trừ ví")
        self.cboPackage.setCurrentIndex(0)
        self.spnContractBudget.setValue(5_000_000)
        self.dateContractStart.setDate(QDate.currentDate())
        self.dateContractEnd.setDate(QDate.currentDate().addDays(30))
        self.txtContractManager.clear()
        self.txtContractObjective.clear()
        self.tblServices.blockSignals(True)
        self.tblServices.clearSelection()
        self.tblServices.blockSignals(False)

    def create_contract(self) -> None:
        if not self.selected_client_id:
            return
        try:
            if self.editing_contract_id:
                self.service.update_service_contract(
                    self.editing_contract_id,
                    {
                        "customer_id": self.selected_client_id,
                        "package_id": int(self.cboPackage.currentData()),
                        "budget": self.spnContractBudget.value(),
                        "start_date": self.dateContractStart.date().toPyDate(),
                        "end_date": self.dateContractEnd.date().toPyDate(),
                        "manager": self.txtContractManager.text().strip(),
                        "objective": self.txtContractObjective.toPlainText().strip(),
                    }
                )
                self.statusBar().showMessage("Đã cập nhật hợp đồng dịch vụ.", 4000)
            else:
                self.service.create_service_contract(
                    {
                        "customer_id": self.selected_client_id,
                        "package_id": int(self.cboPackage.currentData()),
                        "budget": self.spnContractBudget.value(),
                        "start_date": self.dateContractStart.date().toPyDate(),
                        "end_date": self.dateContractEnd.date().toPyDate(),
                        "manager": self.txtContractManager.text().strip(),
                        "objective": self.txtContractObjective.toPlainText().strip(),
                    }
                )
                self.statusBar().showMessage("Đã tạo hợp đồng dịch vụ và trừ ví khách hàng.", 4000)
        except ValueError as error:
            msg = "Không thể cập nhật hợp đồng" if self.editing_contract_id else "Không thể tạo hợp đồng"
            self._message(msg, str(error), QMessageBox.Icon.Warning)
            return

        self.clear_contract_form()
        self.refresh_current_view()

    def on_active_service_selected(self) -> None:
        campaign_id = self._selected_campaign_id(self.tblActiveServices)
        if campaign_id is None:
            return
        self._select_service_row(campaign_id)
        self.detailTabs.setCurrentIndex(1)

    def on_service_selected(self) -> None:
        campaign = self._selected_campaign()
        if not campaign:
            return
        self._set_combo_text(self.cboWorkflow, campaign["workflow_step"])
        self.spnSpent.setValue(campaign["spent"])
        self.spnCtr.setValue(campaign["ctr"])
        self.spnRoi.setValue(campaign["roi"])
        self.spnCpc.setValue(campaign["cpc"])
        end_date = campaign.get("end_date", "")
        if end_date:
            from datetime import date as dt_date
            try:
                parts = str(end_date).split("-")
                d = QDate(int(parts[0]), int(parts[1]), int(parts[2]))
                self.dateServiceEnd.setDate(d)
            except (IndexError, ValueError):
                pass

        self.editing_contract_id = int(campaign["id"])
        self.lblEditingContract.setText(f"Đang sửa hợp đồng: <b>{campaign['code']}</b> - {campaign['name']}")
        self.lblEditingContract.show()
        self.btnNewContract.show()
        self.btnCreateContract.setText("Cập nhật hợp đồng")

        package_id = campaign.get("package_id")
        if package_id:
            self._set_combo_data(self.cboPackage, package_id)
        self.spnContractBudget.setValue(campaign["budget"])
        start = campaign.get("start_date", "")
        if start:
            parts = str(start).split("-")
            self.dateContractStart.setDate(QDate(int(parts[0]), int(parts[1]), int(parts[2])))
        end = campaign.get("end_date", "")
        if end:
            parts = str(end).split("-")
            self.dateContractEnd.setDate(QDate(int(parts[0]), int(parts[1]), int(parts[2])))
        self.txtContractManager.setText(campaign.get("manager", ""))
        self.txtContractObjective.setPlainText(campaign.get("objective", ""))

    def update_info(self) -> None:
        campaign_id = self._selected_campaign_id(self.tblServices)
        if campaign_id is None:
            self._message("Chưa chọn dịch vụ", "Vui lòng chọn một dịch vụ trong bảng.", QMessageBox.Icon.Warning)
            return
        try:
            self.service.update_campaign_performance(
                {
                    "id": campaign_id,
                    "workflow_step": self.cboWorkflow.currentText(),
                    "spent": self.spnSpent.value(),
                    "ctr": self.spnCtr.value(),
                    "roi": self.spnRoi.value(),
                    "cpc": self.spnCpc.value(),
                    "end_date": self.dateServiceEnd.date().toPyDate(),
                }
            )
        except ValueError as error:
            self._message("Không thể cập nhật", str(error), QMessageBox.Icon.Warning)
            return
        self.load_profile(self.selected_client_id)
        self.statusBar().showMessage("Đã cập nhật thông tin dịch vụ.", 3000)

    def delete_contract(self) -> None:
        campaign_id = self._selected_campaign_id(self.tblServices)
        if campaign_id is None:
            self._message("Chưa chọn hợp đồng", "Vui lòng chọn một hợp đồng trong bảng.", QMessageBox.Icon.Warning)
            return
        if not self._confirm("Xác nhận xóa", "Bạn có chắc muốn xóa hợp đồng này? Hành động này không thể hoàn tác."):
            return
        try:
            self.service.delete_campaign(campaign_id)
        except ValueError as error:
            self._message("Không thể xóa hợp đồng", str(error), QMessageBox.Icon.Warning)
            return
        self.load_profile(self.selected_client_id)
        self.statusBar().showMessage("Đã xóa hợp đồng dịch vụ.", 3000)

    def deposit_wallet(self) -> None:
        if not self.selected_client_id:
            return
        try:
            self.service.deposit_wallet(
                self.selected_client_id,
                self.spnDepositAmount.value(),
                self.txtDepositNote.text().strip(),
            )
        except ValueError as error:
            self._message("Không thể nạp ví", str(error), QMessageBox.Icon.Warning)
            return
        self.txtDepositNote.clear()
        self.refresh_current_view()
        self.statusBar().showMessage("Đã nạp tiền vào ví nội bộ.", 3000)

    def withdraw_earnings(self) -> None:
        if not self.selected_client_id:
            return
        if not self._confirm("Xác nhận rút thu hoạch", "Bạn có chắc muốn rút toàn bộ thu hoạch đang chờ vào số dư ví?"):
            return
        try:
            amount = self.service.withdraw_all_earnings(self.selected_client_id)
        except ValueError as error:
            self._message("Không thể rút thu hoạch", str(error), QMessageBox.Icon.Warning)
            return
        self.refresh_current_view()
        self.statusBar().showMessage(f"Đã rút {format_currency(amount)} thu hoạch vào số dư ví.", 4000)

    def open_new_client_dialog(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Thêm khách hàng")
        layout = QFormLayout(dialog)
        layout.setHorizontalSpacing(12)
        layout.setVerticalSpacing(10)

        txt_code = QLineEdit(self.service.generate_code("KH"))
        txt_name = QLineEdit()
        txt_company = QLineEdit()
        txt_phone = QLineEdit()
        txt_email = QLineEdit()
        cbo_status = QComboBox()
        cbo_status.addItems(self.service.CUSTOMER_STATUSES)
        txt_address = QLineEdit()
        spn_balance = self._money_spinbox()
        txt_note = QPlainTextEdit()
        txt_note.setFixedHeight(70)

        layout.addRow("Mã khách", txt_code)
        layout.addRow("Tên khách", txt_name)
        layout.addRow("Doanh nghiệp", txt_company)
        layout.addRow("Điện thoại", txt_phone)
        layout.addRow("Email", txt_email)
        layout.addRow("Địa chỉ", txt_address)
        layout.addRow("Trạng thái", cbo_status)
        layout.addRow("Số dư ban đầu", spn_balance)
        layout.addRow("Ghi chú", txt_note)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Lưu")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Hủy")
        layout.addRow(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        if not txt_name.text().strip():
            self._message("Thiếu dữ liệu", "Tên khách hàng không được để trống.", QMessageBox.Icon.Warning)
            return

        try:
            new_id = self.service.save_customer(
                {
                    "code": txt_code.text().strip(),
                    "name": txt_name.text().strip(),
                    "company": txt_company.text().strip(),
                    "phone": txt_phone.text().strip(),
                    "email": txt_email.text().strip(),
                    "address": txt_address.text().strip(),
                    "status": cbo_status.currentText(),
                    "internal_balance": spn_balance.value(),
                    "note": txt_note.toPlainText().strip(),
                }
            )
        except ValueError as error:
            self._message("Không thể lưu khách hàng", str(error), QMessageBox.Icon.Warning)
            return

        self.selected_client_id = new_id
        self.load_clients()
        self.statusBar().showMessage("Đã thêm hồ sơ khách hàng.", 3000)

    def edit_client_dialog(self) -> None:
        if not self.selected_client_id or not self.current_profile:
            return
        client = self.current_profile["client"]

        dialog = QDialog(self)
        dialog.setWindowTitle("Sửa thông tin khách hàng")
        layout = QFormLayout(dialog)
        layout.setHorizontalSpacing(12)
        layout.setVerticalSpacing(10)

        txt_code = QLineEdit(client["code"])
        txt_name = QLineEdit(client["name"])
        txt_company = QLineEdit(client.get("company", ""))
        txt_phone = QLineEdit(client.get("phone", ""))
        txt_email = QLineEdit(client.get("email", ""))
        txt_address = QLineEdit(client.get("address", ""))
        cbo_status = QComboBox()
        cbo_status.addItems(self.service.CUSTOMER_STATUSES)
        self._set_combo_text(cbo_status, client["status"])
        spn_balance = self._money_spinbox()
        spn_balance.setValue(client["internal_balance"])
        txt_note = QPlainTextEdit()
        txt_note.setFixedHeight(70)
        txt_note.setPlainText(client.get("note", ""))

        layout.addRow("Mã khách", txt_code)
        layout.addRow("Tên khách", txt_name)
        layout.addRow("Doanh nghiệp", txt_company)
        layout.addRow("Điện thoại", txt_phone)
        layout.addRow("Email", txt_email)
        layout.addRow("Địa chỉ", txt_address)
        layout.addRow("Trạng thái", cbo_status)
        layout.addRow("Số dư ví", spn_balance)
        layout.addRow("Ghi chú", txt_note)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Lưu")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Hủy")
        layout.addRow(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        if not txt_name.text().strip():
            self._message("Thiếu dữ liệu", "Tên khách hàng không được để trống.", QMessageBox.Icon.Warning)
            return

        try:
            self.service.save_customer(
                {
                    "id": self.selected_client_id,
                    "code": txt_code.text().strip(),
                    "name": txt_name.text().strip(),
                    "company": txt_company.text().strip(),
                    "phone": txt_phone.text().strip(),
                    "email": txt_email.text().strip(),
                    "address": txt_address.text().strip(),
                    "status": cbo_status.currentText(),
                    "internal_balance": spn_balance.value(),
                    "note": txt_note.toPlainText().strip(),
                }
            )
        except ValueError as error:
            self._message("Không thể sửa khách hàng", str(error), QMessageBox.Icon.Warning)
            return

        self.load_profile(self.selected_client_id)
        self.load_clients()
        self.statusBar().showMessage("Đã cập nhật thông tin khách hàng.", 3000)

    def delete_client(self) -> None:
        if not self.selected_client_id:
            return
        if not self._confirm("Xác nhận xóa", "Bạn có chắc muốn xóa khách hàng này? Toàn bộ hợp đồng, giao dịch và dữ liệu liên quan sẽ bị xóa."):
            return
        try:
            self.service.delete_customer(self.selected_client_id)
        except ValueError as error:
            self._message("Không thể xóa khách hàng", str(error), QMessageBox.Icon.Warning)
            return

        self.selected_client_id = None
        self.current_profile = None
        self.detailStack.setCurrentWidget(self.emptyPage)
        self.load_clients()
        self.statusBar().showMessage("Đã xóa khách hàng.", 3000)

    def export_report(self) -> None:
        month = self.spnReportMonth.value()
        year = self.spnReportYear.value()
        suggested = self.export_dir / f"bao_cao_service_crm_{year}_{month:02d}.xlsx"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Chọn nơi lưu báo cáo",
            str(suggested),
            "Tệp bảng tính (*.xlsx)",
        )
        if not file_path:
            return
        exported = self.service.export_report(Path(file_path), month, year)
        self._message("Xuất thành công", f"Đã xuất báo cáo tại:\n{exported}")

    def export_client_snapshot(self) -> None:
        if not self.current_profile:
            return
        client = self.current_profile["client"]
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Hồ sơ khách hàng: {client['name']}")
        dialog.resize(500, 600)
        layout = QVBoxLayout(dialog)
        
        form_group = QGroupBox("Thông tin chi tiết")
        form_layout = QFormLayout(form_group)
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        form_layout.setSpacing(12)
        
        def add_field(label: str, value: Any) -> None:
            text = str(value).strip() if value else "---"
            lbl_val = QLabel(text)
            lbl_val.setWordWrap(True)
            lbl_val.setStyleSheet("font-weight: 700; color: #111827;")
            form_layout.addRow(label + ":", lbl_val)
            
        add_field("Mã KH", client.get("code"))
        add_field("Tên khách hàng", client.get("name"))
        add_field("Công ty", client.get("company"))
        add_field("Điện thoại", client.get("phone"))
        add_field("Email", client.get("email"))
        add_field("Địa chỉ", client.get("address"))
        add_field("Trạng thái", client.get("status"))
        add_field("Hạng thành viên", f"{client.get('tier')} (Giảm {client.get('discount_percent')}%)")
        add_field("Số dư ví hiện tại", format_currency(client.get("internal_balance")))
        add_field("Tổng nạp tích lũy", format_currency(client.get("total_revenue")))
        add_field("Dịch vụ đã thuê", client.get("campaign_count"))
        add_field("Dịch vụ đang vận hành", client.get("active_campaigns"))
        add_field("Ghi chú", client.get("note"))
        
        layout.addWidget(form_group)
        
        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btn_box.rejected.connect(dialog.reject)
        layout.addWidget(btn_box)
        
        dialog.exec()

    def _selected_campaign_id(self, table: QTableWidget) -> int | None:
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 0)
        if not item:
            return None
        return int(item.text())

    def _selected_package_id(self) -> int | None:
        row = self.tblPackageCatalog.currentRow()
        if row < 0:
            return None
        item = self.tblPackageCatalog.item(row, 0)
        if not item:
            return None
        return int(item.text())

    def _selected_campaign(self) -> dict[str, Any] | None:
        campaign_id = self._selected_campaign_id(self.tblServices)
        if not campaign_id or not self.current_profile:
            return None
        for campaign in self.current_profile["campaigns"]:
            if int(campaign["id"]) == campaign_id:
                return campaign
        return None

    def _select_service_row(self, campaign_id: int) -> None:
        for row in range(self.tblServices.rowCount()):
            item = self.tblServices.item(row, 0)
            if item and int(item.text()) == campaign_id:
                self.tblServices.selectRow(row)
                return

    def _make_item(self, value: Any, align_right: bool = False) -> QTableWidgetItem:
        item = QTableWidgetItem("" if value is None else str(value))
        alignment = Qt.AlignmentFlag.AlignVCenter
        if align_right:
            alignment |= Qt.AlignmentFlag.AlignRight
        item.setTextAlignment(int(alignment))
        return item

    def _message(self, title: str, text: str, icon: QMessageBox.Icon = QMessageBox.Icon.Information) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setIcon(icon)
        box.setText(text)
        box.addButton("Đóng", QMessageBox.ButtonRole.AcceptRole)
        box.exec()

    def _confirm(self, title: str, text: str) -> bool:
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setIcon(QMessageBox.Icon.Question)
        box.setText(text)
        yes_button = box.addButton("Có", QMessageBox.ButtonRole.YesRole)
        box.addButton("Không", QMessageBox.ButtonRole.NoRole)
        box.exec()
        return box.clickedButton() == yes_button

    def _set_combo_data(self, combo: QComboBox, value: Any) -> None:
        if value is None:
            return
        for index in range(combo.count()):
            if combo.itemData(index) == value:
                combo.setCurrentIndex(index)
                return

    def _set_combo_text(self, combo: QComboBox, text: str) -> None:
        index = combo.findText(text)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _initials(self, name: str) -> str:
        parts = [part for part in name.strip().split() if part]
        if not parts:
            return "KH"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return f"{parts[0][0]}{parts[-1][0]}".upper()

    def _tier_style(self, tier: str) -> str:
        colors = {
            "Vàng": ("#b45309", "#fffbeb"),
            "Bạc": ("#475569", "#f8fafc"),
            "Đồng": ("#92400e", "#fff7ed"),
        }
        fg, bg = colors.get(tier, ("#2563eb", "#eff6ff"))
        return f"color: {fg}; background: {bg}; border: 1px solid {fg}; border-radius: 6px; padding: 4px 8px; font-weight: 700;"

def run_app() -> None:
    application = QApplication(sys.argv)
    window = MainWindow()
    application.setWindowIcon(window.windowIcon())
    window.show()
    sys.exit(application.exec())
