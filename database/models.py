"""Database models for Network Pharmacology Platform."""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    Table,
    Boolean,
    JSON,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Compound(Base):
    """Compound/Drug information."""

    __tablename__ = "compounds"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False, index=True)
    pubchem_cid = Column(String(50), index=True)
    chembl_id = Column(String(50), index=True)
    drugbank_id = Column(String(50), index=True)
    smiles = Column(Text)
    inchi = Column(Text)
    inchikey = Column(String(27), index=True)
    molecular_formula = Column(String(255))
    molecular_weight = Column(Float)
    canonical_smiles = Column(Text)

    # ADME properties
    logp = Column(Float)
    hbd = Column(Integer)  # Hydrogen bond donors
    hba = Column(Integer)  # Hydrogen bond acceptors
    tpsa = Column(Float)  # Topological polar surface area
    rotatable_bonds = Column(Integer)

    # Metadata
    source = Column(String(50))  # pubchem, chembl, drugbank, tcmsp
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    targets = relationship("CompoundTarget", back_populates="compound")


class Target(Base):
    """Target protein/gene information."""

    __tablename__ = "targets"

    id = Column(Integer, primary_key=True)
    gene_symbol = Column(String(50), nullable=False, index=True)
    gene_name = Column(String(255))
    uniprot_id = Column(String(20), index=True)
    entrez_id = Column(String(20), index=True)
    ensembl_id = Column(String(20), index=True)

    # Protein information
    protein_name = Column(String(255))
    organism = Column(String(100))
    organism_id = Column(Integer)  # NCBI Taxonomy ID

    # Target class
    target_class = Column(String(100))
    target_type = Column(String(50))  # enzyme, GPCR, kinase, etc.

    # Metadata
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    compounds = relationship("CompoundTarget", back_populates="target")
    diseases = relationship("TargetDisease", back_populates="target")


class Disease(Base):
    """Disease information."""

    __tablename__ = "diseases"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False, index=True)
    disease_id = Column(String(50), index=True)  # DOID, MESH, etc.
    disease_type = Column(String(100))
    description = Column(Text)

    # Disease classification
    category = Column(String(100))
    icd10_code = Column(String(20))

    # Metadata
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    targets = relationship("TargetDisease", back_populates="disease")


class Protein(Base):
    """Protein information for PPI networks."""

    __tablename__ = "proteins"

    id = Column(Integer, primary_key=True)
    uniprot_id = Column(String(20), nullable=False, unique=True, index=True)
    gene_symbol = Column(String(50), index=True)
    protein_name = Column(String(255))
    organism = Column(String(100))
    organism_id = Column(Integer)

    # Sequence information
    sequence = Column(Text)
    sequence_length = Column(Integer)

    # Function
    function_description = Column(Text)
    subcellular_location = Column(String(255))

    # Metadata
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    interactions_as_protein1 = relationship(
        "ProteinInteraction",
        foreign_keys="ProteinInteraction.protein1_id",
        back_populates="protein1"
    )
    interactions_as_protein2 = relationship(
        "ProteinInteraction",
        foreign_keys="ProteinInteraction.protein2_id",
        back_populates="protein2"
    )
    pathways = relationship("PathwayProtein", back_populates="protein")


class Pathway(Base):
    """Pathway information."""

    __tablename__ = "pathways"

    id = Column(Integer, primary_key=True)
    pathway_id = Column(String(50), nullable=False, unique=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)

    # Pathway classification
    category = Column(String(100))
    subcategory = Column(String(100))

    # Database source
    database = Column(String(50))  # KEGG, Reactome, GO, etc.

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    proteins = relationship("PathwayProtein", back_populates="pathway")


class CompoundTarget(Base):
    """Compound-Target association."""

    __tablename__ = "compound_targets"

    id = Column(Integer, primary_key=True)
    compound_id = Column(Integer, ForeignKey("compounds.id"), nullable=False)
    target_id = Column(Integer, ForeignKey("targets.id"), nullable=False)

    # Interaction information
    activity_type = Column(String(50))  # inhibitor, agonist, etc.
    activity_value = Column(Float)
    activity_unit = Column(String(20))

    # Prediction scores
    prediction_score = Column(Float)
    confidence_score = Column(Float)

    # Bioactivity
    ic50 = Column(Float)
    ki = Column(Float)
    kd = Column(Float)
    ec50 = Column(Float)

    # Metadata
    source = Column(String(50))
    prediction_method = Column(String(100))
    evidence_type = Column(String(50))  # experimental, predicted
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    compound = relationship("Compound", back_populates="targets")
    target = relationship("Target", back_populates="compounds")


class TargetDisease(Base):
    """Target-Disease association."""

    __tablename__ = "target_diseases"

    id = Column(Integer, primary_key=True)
    target_id = Column(Integer, ForeignKey("targets.id"), nullable=False)
    disease_id = Column(Integer, ForeignKey("diseases.id"), nullable=False)

    # Association strength
    score = Column(Float)
    evidence_level = Column(String(50))

    # Metadata
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    target = relationship("Target", back_populates="diseases")
    disease = relationship("Disease", back_populates="targets")


class ProteinInteraction(Base):
    """Protein-Protein Interaction."""

    __tablename__ = "protein_interactions"

    id = Column(Integer, primary_key=True)
    protein1_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    protein2_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)

    # Interaction information
    interaction_type = Column(String(100))
    confidence_score = Column(Float)
    combined_score = Column(Float)  # STRING combined score

    # Evidence
    experimental_evidence = Column(Float)
    database_evidence = Column(Float)
    text_mining_evidence = Column(Float)
    coexpression_evidence = Column(Float)

    # Metadata
    source = Column(String(50))
    detection_method = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    protein1 = relationship(
        "Protein",
        foreign_keys=[protein1_id],
        back_populates="interactions_as_protein1"
    )
    protein2 = relationship(
        "Protein",
        foreign_keys=[protein2_id],
        back_populates="interactions_as_protein2"
    )


class PathwayProtein(Base):
    """Pathway-Protein association."""

    __tablename__ = "pathway_proteins"

    id = Column(Integer, primary_key=True)
    pathway_id = Column(Integer, ForeignKey("pathways.id"), nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)

    # Role in pathway
    role = Column(String(100))

    # Metadata
    source = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    pathway = relationship("Pathway", back_populates="proteins")
    protein = relationship("Protein", back_populates="pathways")


class CacheEntry(Base):
    """Cache for API and scraping results."""

    __tablename__ = "cache"

    id = Column(Integer, primary_key=True)
    cache_key = Column(String(255), nullable=False, unique=True, index=True)
    cache_value = Column(JSON, nullable=False)

    # Cache metadata
    source = Column(String(50))
    query_type = Column(String(50))

    # Expiry
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    expires_at = Column(DateTime, index=True)
    last_accessed = Column(DateTime, default=datetime.utcnow)
    access_count = Column(Integer, default=0)

    # Size tracking
    size_bytes = Column(Integer)


class AnalysisResult(Base):
    """Store complete analysis results."""

    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True)
    result_id = Column(String(50), nullable=False, unique=True, index=True)

    # Input parameters
    compound_name = Column(String(255))
    compound_id = Column(Integer, ForeignKey("compounds.id"))
    disease_name = Column(String(255))
    species = Column(String(100))

    # Analysis data (stored as JSON)
    targets_data = Column(JSON)
    ppi_network_data = Column(JSON)
    pathways_data = Column(JSON)
    enrichment_data = Column(JSON)

    # Statistics
    num_targets = Column(Integer)
    num_interactions = Column(Integer)
    num_pathways = Column(Integer)

    # Status
    status = Column(String(50))  # completed, failed, in_progress
    error_message = Column(Text)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)

    # User tracking (optional)
    user_id = Column(String(100))
    session_id = Column(String(100))
