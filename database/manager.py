"""Database manager for Network Pharmacology Platform."""

import os
import hashlib
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from pathlib import Path

from sqlalchemy import create_engine, and_, or_
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError

from .models import (
    Base,
    Compound,
    Target,
    Disease,
    Protein,
    Pathway,
    CompoundTarget,
    TargetDisease,
    ProteinInteraction,
    PathwayProtein,
    CacheEntry,
    AnalysisResult,
)


class DatabaseManager:
    """Manage database operations and caching."""

    def __init__(self, db_path: str = "data/netpharm.db", cache_ttl: int = 86400):
        """
        Initialize database manager.

        Args:
            db_path: Path to SQLite database file
            cache_ttl: Cache time-to-live in seconds (default: 24 hours)
        """
        self.db_path = db_path
        self.cache_ttl = cache_ttl

        # Create data directory if it doesn't exist
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        # Create engine and session
        self.engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()

    def close(self):
        """Close database connection."""
        self.engine.dispose()

    # ========== Cache Methods ==========

    def _generate_cache_key(self, source: str, query_type: str, **params) -> str:
        """Generate a unique cache key."""
        key_data = f"{source}:{query_type}:{json.dumps(params, sort_keys=True)}"
        return hashlib.sha256(key_data.encode()).hexdigest()

    def get_cached(
        self, source: str, query_type: str, **params
    ) -> Optional[Dict[str, Any]]:
        """Retrieve cached data if available and not expired."""
        cache_key = self._generate_cache_key(source, query_type, **params)

        with self.get_session() as session:
            cache_entry = (
                session.query(CacheEntry)
                .filter(
                    and_(
                        CacheEntry.cache_key == cache_key,
                        CacheEntry.expires_at > datetime.utcnow(),
                    )
                )
                .first()
            )

            if cache_entry:
                # Update access statistics
                cache_entry.last_accessed = datetime.utcnow()
                cache_entry.access_count += 1
                session.commit()
                return cache_entry.cache_value

        return None

    def set_cached(
        self,
        source: str,
        query_type: str,
        data: Dict[str, Any],
        ttl: Optional[int] = None,
        **params,
    ):
        """Store data in cache."""
        cache_key = self._generate_cache_key(source, query_type, **params)
        ttl = ttl or self.cache_ttl

        cache_value = json.dumps(data) if not isinstance(data, str) else data
        size_bytes = len(cache_value.encode())

        expires_at = datetime.utcnow() + timedelta(seconds=ttl)

        with self.get_session() as session:
            # Check if cache entry exists
            cache_entry = (
                session.query(CacheEntry)
                .filter(CacheEntry.cache_key == cache_key)
                .first()
            )

            if cache_entry:
                # Update existing entry
                cache_entry.cache_value = data
                cache_entry.expires_at = expires_at
                cache_entry.size_bytes = size_bytes
                cache_entry.created_at = datetime.utcnow()
            else:
                # Create new entry
                cache_entry = CacheEntry(
                    cache_key=cache_key,
                    cache_value=data,
                    source=source,
                    query_type=query_type,
                    expires_at=expires_at,
                    size_bytes=size_bytes,
                )
                session.add(cache_entry)

            session.commit()

    def clear_expired_cache(self):
        """Remove expired cache entries."""
        with self.get_session() as session:
            deleted = (
                session.query(CacheEntry)
                .filter(CacheEntry.expires_at <= datetime.utcnow())
                .delete()
            )
            session.commit()
            return deleted

    # ========== Compound Methods ==========

    def add_compound(self, **compound_data) -> Compound:
        """Add or update a compound."""
        with self.get_session() as session:
            # Check if compound exists
            compound = None
            if "pubchem_cid" in compound_data and compound_data["pubchem_cid"]:
                compound = (
                    session.query(Compound)
                    .filter(Compound.pubchem_cid == compound_data["pubchem_cid"])
                    .first()
                )
            elif "inchikey" in compound_data and compound_data["inchikey"]:
                compound = (
                    session.query(Compound)
                    .filter(Compound.inchikey == compound_data["inchikey"])
                    .first()
                )

            if compound:
                # Update existing compound
                for key, value in compound_data.items():
                    setattr(compound, key, value)
            else:
                # Create new compound
                compound = Compound(**compound_data)
                session.add(compound)

            session.commit()
            session.refresh(compound)
            return compound

    def get_compound(
        self,
        name: Optional[str] = None,
        pubchem_cid: Optional[str] = None,
        inchikey: Optional[str] = None,
    ) -> Optional[Compound]:
        """Get compound by name, PubChem CID, or InChIKey."""
        with self.get_session() as session:
            query = session.query(Compound)

            if pubchem_cid:
                return query.filter(Compound.pubchem_cid == pubchem_cid).first()
            elif inchikey:
                return query.filter(Compound.inchikey == inchikey).first()
            elif name:
                return query.filter(Compound.name.ilike(f"%{name}%")).first()

        return None

    # ========== Target Methods ==========

    def add_target(self, **target_data) -> Target:
        """Add or update a target."""
        with self.get_session() as session:
            # Check if target exists
            target = None
            if "uniprot_id" in target_data and target_data["uniprot_id"]:
                target = (
                    session.query(Target)
                    .filter(Target.uniprot_id == target_data["uniprot_id"])
                    .first()
                )
            elif "gene_symbol" in target_data:
                target = (
                    session.query(Target)
                    .filter(Target.gene_symbol == target_data["gene_symbol"])
                    .first()
                )

            if target:
                for key, value in target_data.items():
                    setattr(target, key, value)
            else:
                target = Target(**target_data)
                session.add(target)

            session.commit()
            session.refresh(target)
            return target

    def get_target(
        self, gene_symbol: Optional[str] = None, uniprot_id: Optional[str] = None
    ) -> Optional[Target]:
        """Get target by gene symbol or UniProt ID."""
        with self.get_session() as session:
            query = session.query(Target)

            if uniprot_id:
                return query.filter(Target.uniprot_id == uniprot_id).first()
            elif gene_symbol:
                return query.filter(Target.gene_symbol == gene_symbol).first()

        return None

    # ========== Compound-Target Methods ==========

    def add_compound_target(
        self, compound_id: int, target_id: int, **association_data
    ) -> CompoundTarget:
        """Add compound-target association."""
        with self.get_session() as session:
            # Check if association exists
            ct = (
                session.query(CompoundTarget)
                .filter(
                    and_(
                        CompoundTarget.compound_id == compound_id,
                        CompoundTarget.target_id == target_id,
                    )
                )
                .first()
            )

            if ct:
                # Update existing association
                for key, value in association_data.items():
                    setattr(ct, key, value)
            else:
                # Create new association
                ct = CompoundTarget(
                    compound_id=compound_id, target_id=target_id, **association_data
                )
                session.add(ct)

            session.commit()
            session.refresh(ct)
            return ct

    def get_compound_targets(self, compound_id: int) -> List[CompoundTarget]:
        """Get all targets for a compound."""
        with self.get_session() as session:
            return (
                session.query(CompoundTarget)
                .filter(CompoundTarget.compound_id == compound_id)
                .all()
            )

    # ========== Protein Methods ==========

    def add_protein(self, **protein_data) -> Protein:
        """Add or update a protein."""
        with self.get_session() as session:
            protein = (
                session.query(Protein)
                .filter(Protein.uniprot_id == protein_data["uniprot_id"])
                .first()
            )

            if protein:
                for key, value in protein_data.items():
                    setattr(protein, key, value)
            else:
                protein = Protein(**protein_data)
                session.add(protein)

            session.commit()
            session.refresh(protein)
            return protein

    def add_protein_interaction(
        self, protein1_id: int, protein2_id: int, **interaction_data
    ) -> ProteinInteraction:
        """Add protein-protein interaction."""
        with self.get_session() as session:
            # Ensure consistent ordering (lower ID first)
            if protein1_id > protein2_id:
                protein1_id, protein2_id = protein2_id, protein1_id

            interaction = (
                session.query(ProteinInteraction)
                .filter(
                    and_(
                        ProteinInteraction.protein1_id == protein1_id,
                        ProteinInteraction.protein2_id == protein2_id,
                    )
                )
                .first()
            )

            if interaction:
                for key, value in interaction_data.items():
                    setattr(interaction, key, value)
            else:
                interaction = ProteinInteraction(
                    protein1_id=protein1_id,
                    protein2_id=protein2_id,
                    **interaction_data,
                )
                session.add(interaction)

            session.commit()
            session.refresh(interaction)
            return interaction

    # ========== Pathway Methods ==========

    def add_pathway(self, **pathway_data) -> Pathway:
        """Add or update a pathway."""
        with self.get_session() as session:
            pathway = (
                session.query(Pathway)
                .filter(Pathway.pathway_id == pathway_data["pathway_id"])
                .first()
            )

            if pathway:
                for key, value in pathway_data.items():
                    setattr(pathway, key, value)
            else:
                pathway = Pathway(**pathway_data)
                session.add(pathway)

            session.commit()
            session.refresh(pathway)
            return pathway

    def add_pathway_protein(
        self, pathway_id: int, protein_id: int, **association_data
    ) -> PathwayProtein:
        """Add pathway-protein association."""
        with self.get_session() as session:
            pp = (
                session.query(PathwayProtein)
                .filter(
                    and_(
                        PathwayProtein.pathway_id == pathway_id,
                        PathwayProtein.protein_id == protein_id,
                    )
                )
                .first()
            )

            if pp:
                for key, value in association_data.items():
                    setattr(pp, key, value)
            else:
                pp = PathwayProtein(
                    pathway_id=pathway_id, protein_id=protein_id, **association_data
                )
                session.add(pp)

            session.commit()
            session.refresh(pp)
            return pp

    # ========== Analysis Result Methods ==========

    def save_analysis_result(self, result_id: str, **result_data) -> AnalysisResult:
        """Save complete analysis result."""
        with self.get_session() as session:
            result = (
                session.query(AnalysisResult)
                .filter(AnalysisResult.result_id == result_id)
                .first()
            )

            if result:
                for key, value in result_data.items():
                    setattr(result, key, value)
            else:
                result = AnalysisResult(result_id=result_id, **result_data)
                session.add(result)

            session.commit()
            session.refresh(result)
            return result

    def get_analysis_result(self, result_id: str) -> Optional[AnalysisResult]:
        """Get analysis result by ID."""
        with self.get_session() as session:
            return (
                session.query(AnalysisResult)
                .filter(AnalysisResult.result_id == result_id)
                .first()
            )
