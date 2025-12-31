# Usage Guide

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd network

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Command Line Interface

```bash
# Run analysis for a compound
python -m core.workflow --compound "Aspirin"

# Using SMILES
python -m core.workflow --smiles "CC(=O)OC1=CC=CC=C1C(=O)O"

# Using PubChem CID
python -m core.workflow --cid 2244

# Save results to file
python -m core.workflow --compound "Aspirin" --output results.json
```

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

# Run analysis
results = workflow.run_analysis(
    compound_name="Aspirin",
    species="human",
    confidence_threshold=0.5,
    max_targets=100
)

# Access results
print(f"Found {len(results['targets'])} targets")
print(f"Network has {results['summary']['num_network_nodes']} nodes")
print(f"Found {results['summary']['num_pathways']} pathways")
```

## Features

### 1. Compound Analysis
- Fetch compound information from PubChem, ChEMBL
- Calculate molecular properties (MW, LogP, TPSA, etc.)
- Store compounds in local database for caching

### 2. Target Prediction
- Experimental data from ChEMBL
- Predicted targets from SwissTargetPrediction (web scraping)
- Multi-target prediction from TargetNet (web scraping)
- Confidence scoring and filtering

### 3. PPI Network Construction
- Build protein-protein interaction networks using STRING
- Network statistics and topology analysis
- Community detection and hub identification
- Network visualization

### 4. Pathway Enrichment
- KEGG pathway analysis
- Reactome pathway enrichment
- Gene Ontology enrichment
- Enrichr multi-library analysis
- Statistical significance testing

### 5. Visualization
- Interactive network visualization (PyVis, Plotly)
- Pathway enrichment charts
- Export to Cytoscape format
- Publication-ready figures

## Advanced Usage

### Custom Configuration

Create a `config.yaml` file:

```yaml
database:
  path: "data/custom.db"
  cache_expiry_days: 30

api:
  max_requests_per_second: 2
  timeout: 60

analysis:
  default_species: "human"
  target_prediction:
    confidence_threshold: 0.6
    max_targets: 50
  ppi_network:
    confidence_score: 0.5
  pathway_enrichment:
    p_value_threshold: 0.01
```

### Using Specific Components

```python
# Compound processing only
from core.compound_processor import CompoundProcessor
processor = CompoundProcessor()
compound = processor.get_compound(name="Aspirin")

# Target prediction only
from core.target_prediction import TargetPredictor
predictor = TargetPredictor()
targets = predictor.predict_targets(
    compound_id=1,
    smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
    confidence_threshold=0.7
)

# Network analysis only
from core.ppi_network import PPINetworkBuilder
builder = PPINetworkBuilder()
network = builder.build_network(
    gene_symbols=["TP53", "BRCA1", "EGFR"],
    confidence_score=0.4
)
```

## Database Access

```python
from database import DatabaseManager

db = DatabaseManager()

# Get compound
compound = db.get_compound(name="Aspirin")

# Get cached data
cached = db.get_cached("pubchem", "compound", name="Aspirin")

# Clear expired cache
db.clear_expired_cache()
```

## Web Scraping Notes

Some databases require web scraping:
- **SwissTargetPrediction**: Requires Selenium (Chrome/Firefox driver)
- **TargetNet**: Requires Selenium
- **PharmMapper**: Requires Selenium (long wait times)
- **TCMSP**: Requires Selenium
- **GeneCards**: HTTP requests only

Make sure to install appropriate WebDriver for your browser.

## Rate Limiting

The platform respects API rate limits:
- PubChem: 5 requests/second
- ChEMBL: 1 request/second
- STRING: 2 requests/second
- KEGG: 1 request/second

Web scrapers include delays to avoid overwhelming servers.

## Troubleshooting

### Common Issues

1. **WebDriver not found**
   ```bash
   # Install Chrome driver
   # macOS
   brew install chromedriver

   # Linux
   apt-get install chromium-chromedriver

   # Or download from: https://chromedriver.chromium.org/
   ```

2. **RDKit import error**
   ```bash
   # Install via conda
   conda install -c conda-forge rdkit
   ```

3. **Database locked**
   ```python
   # Close all database connections
   db.close()
   ```

4. **Memory issues with large networks**
   ```python
   # Limit network size
   workflow.run_analysis(
       compound_name="Aspirin",
       max_targets=50,  # Reduce this
       ppi_confidence=0.7  # Increase this
   )
   ```

## Citation

If you use this platform in your research, please cite:

```
Network Pharmacology Analysis Platform
https://github.com/yourusername/network-pharmacology
```

## Support

For issues and feature requests, please use the GitHub issue tracker.
