# Network Pharmacology Analysis Platform

A comprehensive desktop and web-based platform for network pharmacology analysis, integrating multiple databases for compound analysis, target prediction, PPI network construction, and pathway enrichment.

## Features

- **Compound Analysis**: PubChem, ChEMBL, DrugBank integration
- **Target Prediction**: SwissTargetPrediction, PharmMapper, TargetNet, SEA
- **Disease-Gene Associations**: DisGeNET, GeneCards, OMIM, TTD, CTD
- **PPI Networks**: STRING, BioGRID, IntAct, Reactome
- **Pathway Analysis**: KEGG, Gene Ontology, Reactome, DAVID, Enrichr
- **Protein Information**: UniProt, PDB, AlphaFold DB

## Architecture

```
┌─────────────────────────────────────────────────────┐
│          Desktop GUI (PyQt5) / Web Interface        │
├─────────────────────────────────────────────────────┤
│ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌───────┐     │
│ │Compound │→│ Target  │→│   PPI   │→│Pathway│     │
│ │  Input  │ │Prediction│ │ Network │ │Enrich │     │
│ └─────────┘ └─────────┘ └─────────┘ └───────┘     │
├─────────────────────────────────────────────────────┤
│         API Integration Layer + Web Scraping        │
├─────────────────────────────────────────────────────┤
│      Local Processing (RDKit, NetworkX, pandas)     │
├─────────────────────────────────────────────────────┤
│         SQLite Database (cache & results)           │
└─────────────────────────────────────────────────────┘
```

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd network

# Install dependencies
pip install -r requirements.txt

# For desktop GUI
python gui/main_window.py

# For web interface
python web/app.py
```

## Usage

### Desktop GUI
```bash
python gui/main_window.py
```

### Web Interface
```bash
python web/app.py
# Access at http://localhost:5000
```

### Python API
```python
from core.workflow import NetworkPharmacologyWorkflow

# Initialize workflow
workflow = NetworkPharmacologyWorkflow()

# Run complete analysis
results = workflow.run_analysis(
    compound_name="Aspirin",
    disease="cancer",
    species="human"
)

# Access results
targets = results['targets']
ppi_network = results['ppi_network']
pathways = results['pathways']
```

## Project Structure

- `api_clients/`: REST API clients for databases with official APIs
- `scrapers/`: Web scrapers for databases without APIs
- `core/`: Core workflow and analysis logic
- `database/`: SQLite database models and management
- `gui/`: PyQt5 desktop interface
- `web/`: Flask web interface
- `network_analysis/`: NetworkX-based network analysis
- `visualization/`: Visualization components
- `utils/`: Utility functions and helpers

## Configuration

Edit `config/config.yaml` to configure:
- API keys (if required)
- Cache settings
- Database path
- Scraping parameters

## License

MIT License

## Citation

If you use this software in your research, please cite:
[Your Citation Here]
