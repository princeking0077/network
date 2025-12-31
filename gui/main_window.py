"""Main window for desktop GUI application."""

import sys
from typing import Optional

try:
    from PyQt5.QtWidgets import (
        QApplication,
        QMainWindow,
        QWidget,
        QVBoxLayout,
        QHBoxLayout,
        QPushButton,
        QLineEdit,
        QTextEdit,
        QLabel,
        QTabWidget,
        QProgressBar,
        QMessageBox,
        QFileDialog,
    )
    from PyQt5.QtCore import Qt, QThread, pyqtSignal
    from PyQt5.QtGui import QFont
    PYQT_AVAILABLE = True
except ImportError:
    PYQT_AVAILABLE = False

from core.workflow import NetworkPharmacologyWorkflow
from visualization.network_vis import NetworkVisualizer
from utils.logger import get_logger

logger = get_logger(__name__)


if PYQT_AVAILABLE:
    class AnalysisThread(QThread):
        """Background thread for running analysis."""

        finished = pyqtSignal(dict)
        progress = pyqtSignal(str)
        error = pyqtSignal(str)

        def __init__(self, workflow, params):
            super().__init__()
            self.workflow = workflow
            self.params = params

        def run(self):
            try:
                self.progress.emit("Starting analysis...")
                results = self.workflow.run_analysis(**self.params)
                self.finished.emit(results)
            except Exception as e:
                self.error.emit(str(e))


    class NetworkPharmacologyGUI(QMainWindow):
        """Main GUI window for Network Pharmacology Platform."""

        def __init__(self):
            super().__init__()
            if not PYQT_AVAILABLE:
                raise ImportError("PyQt5 is required for GUI")

            self.workflow = NetworkPharmacologyWorkflow()
            self.analysis_thread = None
            self.results = None

            self.init_ui()

        def init_ui(self):
            """Initialize the user interface."""
            self.setWindowTitle("Network Pharmacology Analysis Platform")
            self.setGeometry(100, 100, 1200, 800)

            # Create central widget
            central_widget = QWidget()
            self.setCentralWidget(central_widget)

            # Main layout
            main_layout = QVBoxLayout()
            central_widget.setLayout(main_layout)

            # Title
            title_label = QLabel("Network Pharmacology Analysis Platform")
            title_font = QFont()
            title_font.setPointSize(16)
            title_font.setBold(True)
            title_label.setFont(title_font)
            title_label.setAlignment(Qt.AlignCenter)
            main_layout.addWidget(title_label)

            # Input section
            input_layout = QHBoxLayout()

            # Compound input
            input_layout.addWidget(QLabel("Compound Name:"))
            self.compound_input = QLineEdit()
            self.compound_input.setPlaceholderText("e.g., Aspirin")
            input_layout.addWidget(self.compound_input)

            # SMILES input
            input_layout.addWidget(QLabel("or SMILES:"))
            self.smiles_input = QLineEdit()
            self.smiles_input.setPlaceholderText("e.g., CC(=O)OC1=CC=CC=C1C(=O)O")
            input_layout.addWidget(self.smiles_input)

            # PubChem CID input
            input_layout.addWidget(QLabel("or CID:"))
            self.cid_input = QLineEdit()
            self.cid_input.setPlaceholderText("e.g., 2244")
            input_layout.addWidget(self.cid_input)

            main_layout.addLayout(input_layout)

            # Run button
            self.run_button = QPushButton("Run Analysis")
            self.run_button.clicked.connect(self.run_analysis)
            self.run_button.setMinimumHeight(40)
            main_layout.addWidget(self.run_button)

            # Progress bar
            self.progress_bar = QProgressBar()
            self.progress_bar.setVisible(False)
            main_layout.addWidget(self.progress_bar)

            # Status label
            self.status_label = QLabel("")
            main_layout.addWidget(self.status_label)

            # Results tabs
            self.tabs = QTabWidget()
            main_layout.addWidget(self.tabs)

            # Summary tab
            self.summary_text = QTextEdit()
            self.summary_text.setReadOnly(True)
            self.tabs.addTab(self.summary_text, "Summary")

            # Targets tab
            self.targets_text = QTextEdit()
            self.targets_text.setReadOnly(True)
            self.tabs.addTab(self.targets_text, "Targets")

            # Network tab
            self.network_text = QTextEdit()
            self.network_text.setReadOnly(True)
            self.tabs.addTab(self.network_text, "Network")

            # Pathways tab
            self.pathways_text = QTextEdit()
            self.pathways_text.setReadOnly(True)
            self.tabs.addTab(self.pathways_text, "Pathways")

            # Export buttons
            export_layout = QHBoxLayout()
            self.export_network_btn = QPushButton("Export Network (HTML)")
            self.export_network_btn.clicked.connect(self.export_network)
            self.export_network_btn.setEnabled(False)
            export_layout.addWidget(self.export_network_btn)

            self.export_results_btn = QPushButton("Export Results (JSON)")
            self.export_results_btn.clicked.connect(self.export_results)
            self.export_results_btn.setEnabled(False)
            export_layout.addWidget(self.export_results_btn)

            main_layout.addLayout(export_layout)

        def run_analysis(self):
            """Run the network pharmacology analysis."""
            # Get inputs
            compound = self.compound_input.text().strip()
            smiles = self.smiles_input.text().strip()
            cid = self.cid_input.text().strip()

            if not compound and not smiles and not cid:
                QMessageBox.warning(
                    self, "Input Required", "Please enter compound name, SMILES, or CID"
                )
                return

            # Prepare parameters
            params = {
                "compound_name": compound if compound else None,
                "smiles": smiles if smiles else None,
                "pubchem_cid": cid if cid else None,
            }

            # Disable input
            self.run_button.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.progress_bar.setRange(0, 0)  # Indeterminate progress
            self.status_label.setText("Running analysis...")

            # Start analysis thread
            self.analysis_thread = AnalysisThread(self.workflow, params)
            self.analysis_thread.finished.connect(self.on_analysis_finished)
            self.analysis_thread.progress.connect(self.on_progress)
            self.analysis_thread.error.connect(self.on_error)
            self.analysis_thread.start()

        def on_progress(self, message):
            """Update progress."""
            self.status_label.setText(message)

        def on_analysis_finished(self, results):
            """Handle analysis completion."""
            self.results = results

            # Re-enable input
            self.run_button.setEnabled(True)
            self.progress_bar.setVisible(False)
            self.export_network_btn.setEnabled(True)
            self.export_results_btn.setEnabled(True)

            if results["status"] == "completed":
                self.status_label.setText("Analysis completed successfully!")
                self.display_results(results)
            else:
                self.status_label.setText(f"Analysis failed: {results.get('error', 'Unknown error')}")

        def on_error(self, error_message):
            """Handle analysis error."""
            self.run_button.setEnabled(True)
            self.progress_bar.setVisible(False)
            self.status_label.setText(f"Error: {error_message}")
            QMessageBox.critical(self, "Analysis Error", error_message)

        def display_results(self, results):
            """Display analysis results in tabs."""
            # Summary
            summary = results.get("summary", {})
            summary_text = f"""
=== Analysis Summary ===

Compound: {summary.get('compound_name', 'Unknown')}
Number of Targets: {summary.get('num_targets', 0)}
Network Nodes: {summary.get('num_network_nodes', 0)}
Network Edges: {summary.get('num_network_edges', 0)}
Pathways Found: {summary.get('num_pathways', 0)}

Top Pathways:
"""
            for i, pathway in enumerate(summary.get("top_pathways", [])[:10], 1):
                summary_text += f"\n{i}. {pathway.get('pathway_name', 'Unknown')}"
                if pathway.get("p_value"):
                    summary_text += f" (p={pathway['p_value']:.2e})"

            self.summary_text.setPlainText(summary_text)

            # Targets
            targets = results.get("targets", [])
            targets_text = f"Found {len(targets)} targets:\n\n"
            for i, target in enumerate(targets[:50], 1):
                targets_text += f"{i}. {target.get('gene_symbol', 'Unknown')} "
                targets_text += f"(confidence: {target.get('confidence_score', 0):.3f})\n"
                if target.get("protein_name"):
                    targets_text += f"   {target['protein_name']}\n"

            self.targets_text.setPlainText(targets_text)

            # Network
            network_data = results.get("ppi_network", {})
            stats = network_data.get("stats", {})
            network_text = f"""
=== Network Statistics ===

Nodes: {stats.get('num_nodes', 0)}
Edges: {stats.get('num_edges', 0)}
Density: {stats.get('density', 0):.4f}
Average Degree: {stats.get('avg_degree', 0):.2f}
Average Clustering: {stats.get('avg_clustering', 0):.4f}
Connected Components: {stats.get('num_components', 0)}
Largest Component Size: {stats.get('largest_component_size', 0)}

Top Hub Nodes:
"""
            for hub in stats.get("top_hub_nodes", [])[:10]:
                network_text += f"\n{hub['node']}: {hub['centrality']:.4f}"

            self.network_text.setPlainText(network_text)

            # Pathways
            pathways = results.get("pathways", {})
            pathways_text = "=== Enriched Pathways ===\n\n"

            for database, pathway_list in pathways.items():
                pathways_text += f"\n{database} ({len(pathway_list)} pathways):\n"
                for i, pathway in enumerate(pathway_list[:10], 1):
                    pathways_text += f"\n{i}. {pathway.get('pathway_name', 'Unknown')}\n"
                    if pathway.get("p_value"):
                        pathways_text += f"   p-value: {pathway['p_value']:.2e}\n"
                    if pathway.get("num_genes"):
                        pathways_text += f"   Genes: {pathway['num_genes']}\n"

            self.pathways_text.setPlainText(pathways_text)

        def export_network(self):
            """Export network visualization."""
            if not self.results:
                return

            filename, _ = QFileDialog.getSaveFileName(
                self, "Save Network", "network.html", "HTML Files (*.html)"
            )

            if filename:
                try:
                    import networkx as nx

                    # Reconstruct network
                    network_data = self.results.get("ppi_network", {})
                    G = nx.Graph()
                    G.add_nodes_from(network_data.get("nodes", []))
                    for edge in network_data.get("edges", []):
                        G.add_edge(edge["source"], edge["target"], weight=edge["weight"])

                    # Export
                    NetworkVisualizer.create_interactive_html(G, filename)
                    QMessageBox.information(self, "Success", f"Network exported to {filename}")
                except Exception as e:
                    QMessageBox.critical(self, "Export Error", str(e))

        def export_results(self):
            """Export results to JSON."""
            if not self.results:
                return

            filename, _ = QFileDialog.getSaveFileName(
                self, "Save Results", "results.json", "JSON Files (*.json)"
            )

            if filename:
                try:
                    import json
                    with open(filename, "w") as f:
                        json.dump(self.results, f, indent=2)
                    QMessageBox.information(self, "Success", f"Results exported to {filename}")
                except Exception as e:
                    QMessageBox.critical(self, "Export Error", str(e))


def main():
    """Main entry point for GUI application."""
    if not PYQT_AVAILABLE:
        print("Error: PyQt5 is not installed. Please install with: pip install PyQt5")
        return 1

    app = QApplication(sys.argv)
    window = NetworkPharmacologyGUI()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
