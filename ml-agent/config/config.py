"""
Simplified application configuration.
Only contains what's actually used: Qdrant config and common constants.
"""

import os
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator
from qdrant_client.http.models import Distance

# Load environment variables
load_dotenv()

# Constants used throughout the codebase
DEFAULT_A_LEN = 8
DEFAULT_WINDOW_SIZE = 100


class QdrantConfig(BaseModel):
    """Configuration for Qdrant vector database."""

    host: str = Field(default="localhost", description="Qdrant server host")
    port: int = Field(default=6333, description="Qdrant HTTP API port")
    grpc_port: int = Field(default=6334, description="Qdrant gRPC API port")
    api_key: Optional[str] = Field(default=None, description="Qdrant API key")
    vector_dimension: int = Field(
        default=24, description="Vector dimension for trading patterns"
    )
    distance_metric: str = Field(
        default="Cosine", description="Distance metric for similarity search"
    )

    @field_validator("vector_dimension")
    @classmethod
    def validate_vector_dimension(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("Vector dimension must be positive")
        return v

    @field_validator("distance_metric")
    @classmethod
    def validate_distance_metric(cls, v: str) -> str:
        valid_metrics = ["Cosine", "Euclidean", "Dot"]
        if v not in valid_metrics:
            raise ValueError(f"Distance metric must be one of {valid_metrics}")
        return v

    @property
    def qdrant_distance(self) -> Distance:
        """Convert string distance metric to Qdrant Distance enum."""
        distance_map = {
            "Cosine": Distance.COSINE,
            "Euclidean": Distance.EUCLID,
            "Dot": Distance.DOT,
        }
        return distance_map[self.distance_metric]

    @classmethod
    def from_env(cls) -> "QdrantConfig":
        """Create from environment variables."""
        return cls(
            host=os.getenv("QDRANT_HOST", "localhost"),
            port=int(os.getenv("QDRANT_PORT", "6333")),
            grpc_port=int(os.getenv("QDRANT_GRPC_PORT", "6334")),
            api_key=os.getenv("QDRANT_API_KEY"),
            vector_dimension=int(os.getenv("VECTOR_DIMENSION", "24")),
            distance_metric=os.getenv("DISTANCE_METRIC", "Cosine"),
        )


# Global configuration instance
qdrant_config = QdrantConfig.from_env()
