"""Flask web application for Network Pharmacology Platform."""

import json
import os
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS

from core.workflow import NetworkPharmacologyWorkflow
from visualization.network_vis import NetworkVisualizer
from utils.logger import setup_logger, get_logger

# Setup logging
setup_logger()
logger = get_logger(__name__)

# Create Flask app
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB max upload

# Enable CORS
CORS(app)

# Initialize workflow
workflow = NetworkPharmacologyWorkflow()

# Store for async results
analysis_results = {}


@app.route("/")
def index():
    """Home page."""
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """Run network pharmacology analysis."""
    try:
        data = request.get_json()

        # Get parameters
        compound_name = data.get("compound_name")
        smiles = data.get("smiles")
        pubchem_cid = data.get("pubchem_cid")
        disease = data.get("disease")

        if not compound_name and not smiles and not pubchem_cid:
            return jsonify({"error": "Please provide compound name, SMILES, or PubChem CID"}), 400

        # Run analysis
        logger.info(f"Starting analysis for: {compound_name or smiles or pubchem_cid}")

        results = workflow.run_analysis(
            compound_name=compound_name,
            smiles=smiles,
            pubchem_cid=pubchem_cid,
            disease=disease,
        )

        # Store results
        result_id = results["result_id"]
        analysis_results[result_id] = results

        return jsonify(results)

    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/results/<result_id>", methods=["GET"])
def get_results(result_id):
    """Get analysis results by ID."""
    if result_id in analysis_results:
        return jsonify(analysis_results[result_id])
    else:
        # Try database
        db_result = workflow.get_result(result_id)
        if db_result:
            return jsonify({
                "result_id": db_result.result_id,
                "compound_name": db_result.compound_name,
                "status": db_result.status,
                "targets_data": db_result.targets_data,
                "ppi_network_data": db_result.ppi_network_data,
                "pathways_data": db_result.pathways_data,
            })
        return jsonify({"error": "Result not found"}), 404


@app.route("/api/compound/<query>", methods=["GET"])
def search_compound(query):
    """Search for compound information."""
    try:
        compound = workflow.compound_processor.get_compound(name=query)
        if compound:
            return jsonify(compound)
        return jsonify({"error": "Compound not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/export/network/<result_id>", methods=["GET"])
def export_network(result_id):
    """Export network visualization."""
    try:
        if result_id not in analysis_results:
            return jsonify({"error": "Result not found"}), 404

        results = analysis_results[result_id]
        network_data = results.get("ppi_network", {})

        # Reconstruct network
        import networkx as nx
        G = nx.Graph()
        G.add_nodes_from(network_data.get("nodes", []))
        for edge in network_data.get("edges", []):
            G.add_edge(edge["source"], edge["target"], weight=edge["weight"])

        # Export to HTML
        output_file = f"static/networks/network_{result_id}.html"
        os.makedirs("static/networks", exist_ok=True)
        NetworkVisualizer.create_interactive_html(G, output_file)

        return send_file(output_file, as_attachment=True)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
    })


def main():
    """Main entry point for web application."""
    # Create static and template directories if they don't exist
    os.makedirs("web/static", exist_ok=True)
    os.makedirs("web/templates", exist_ok=True)

    # Run app
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("DEBUG", "False").lower() == "true"

    logger.info(f"Starting web server on port {port}")
    app.run(host="0.0.0.0", port=port, debug=debug)


if __name__ == "__main__":
    main()
