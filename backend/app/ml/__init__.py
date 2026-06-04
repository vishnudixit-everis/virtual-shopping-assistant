# ML Pipelines
from app.ml.vision import BodyDetector, FaceAnalyzer, ClothingSegmenter
from app.ml.embeddings import CLIPEmbedder, ImageEmbedder, TextEmbedder
from app.ml.tryon import VirtualTryOnEngine
from app.ml.generation import OutfitGenerator

__all__ = [
    "BodyDetector", "FaceAnalyzer", "ClothingSegmenter",
    "CLIPEmbedder", "ImageEmbedder", "TextEmbedder",
    "VirtualTryOnEngine", "OutfitGenerator",
]
