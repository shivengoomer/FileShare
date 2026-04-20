from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger("fileshare")

class AnalysisService:
    _model: Any = None
    _tf: Any = None
    _np: Any = None
    _image_module: Any = None
    _initialized: bool = False

    @classmethod
    def load_model(cls) -> None:
        """
        Best-effort ML initialization.
        If optional ML dependencies are missing, analysis gracefully falls back
        to lightweight heuristics and the backend continues to function.
        """
        if cls._initialized:
            return
        cls._initialized = True

        try:
            import numpy as np
            from PIL import Image
            import tensorflow as tf

            cls._np = np
            cls._image_module = Image
            cls._tf = tf

            model_path = os.getenv("MODEL_PATH")
            if model_path and Path(model_path).exists():
                logger.info("Loading custom ML model from %s", model_path)
                cls._model = tf.keras.models.load_model(model_path)
            else:
                # Prefer imagenet weights, but avoid startup failure if unavailable.
                logger.info("Loading MobileNetV2 model...")
                try:
                    cls._model = tf.keras.applications.MobileNetV2(
                        weights="imagenet",
                        include_top=True,
                        input_shape=(224, 224, 3),
                    )
                except Exception:
                    logger.warning(
                        "Could not load imagenet weights. Falling back to random weights."
                    )
                    cls._model = tf.keras.applications.MobileNetV2(
                        weights=None,
                        include_top=True,
                        input_shape=(224, 224, 3),
                    )

            logger.info("ML analysis model initialized.")
        except Exception as e:
            logger.warning(
                "ML dependencies/model unavailable (%s). Using heuristic analysis only.",
                e,
            )
            cls._model = None
            cls._tf = None
            cls._np = None
            cls._image_module = None

    @classmethod
    async def analyze_file(cls, file_path: Path) -> dict[str, Any]:
        """
        Analyze the file and return normalized intelligence fields.
        ML-backed analysis is used when available; otherwise heuristics are used.
        """
        if not cls._initialized:
            cls.load_model()

        ext = file_path.suffix.lower()
        is_image = ext in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

        if is_image:
            return await cls._analyze_image(file_path)
        return await cls._analyze_binary(file_path)

    @classmethod
    async def _analyze_image(cls, file_path: Path) -> dict[str, Any]:
        """
        Analyze image content using ML when available, otherwise lightweight metadata.
        """
        if cls._model is not None and cls._np is not None and cls._image_module is not None and cls._tf is not None:
            try:
                with cls._image_module.open(file_path) as img:
                    img = img.convert("RGB")
                    img = img.resize((224, 224))
                    img_array = cls._np.array(img).astype("float32") / 255.0
                    img_array = cls._np.expand_dims(img_array, axis=0)

                predictions = cls._model.predict(img_array, verbose=0)
                decoded = cls._tf.keras.applications.mobilenet_v2.decode_predictions(
                    predictions, top=5
                )[0]
                top_1 = decoded[0]
                threat_score = cls._calculate_threat_score(decoded)
                return {
                    "file_type": top_1[1],
                    "confidence": float(top_1[2]),
                    "threat_score": float(threat_score),
                    "tags": [res[1] for res in decoded],
                }
            except Exception as e:
                logger.warning("ML image analysis failed for %s: %s", file_path.name, e)

        # Heuristic fallback: keeps feature working without ML stack.
        try:
            if cls._image_module is not None:
                with cls._image_module.open(file_path) as img:
                    fmt = (img.format or "image").lower()
                    width, height = img.size
                return {
                    "file_type": f"{fmt}_image",
                    "confidence": 0.55,
                    "threat_score": 0.0,
                    "tags": ["image", fmt, f"{width}x{height}"],
                }
        except Exception:
            pass

        return {
            "file_type": "image_file",
            "confidence": 0.5,
            "threat_score": 0.0,
            "tags": ["image"],
        }

    @classmethod
    async def _analyze_binary(cls, file_path: Path) -> dict[str, Any]:
        """
        Heuristic non-image analysis.
        """
        try:
            ext = file_path.suffix.lower()
            risky_ext = {".exe", ".bat", ".cmd", ".com", ".msi", ".scr", ".ps1", ".vbs"}
            threat = 0.9 if ext in risky_ext else 0.05

            return {
                "file_type": ext.replace(".", "") or "binary_data",
                "confidence": 0.95,
                "threat_score": threat,
                "tags": ["binary", "heuristic_analysis"],
            }
        except Exception as e:
            logger.error("Binary analysis error for %s: %s", file_path.name, e)
            raise

    @staticmethod
    def _calculate_threat_score(decoded: list[tuple]) -> float:
        """
        Mock logic for threat score.
        """
        dangerous_labels = {"malware", "virus", "threat", "danger", "bomb"}
        for _, label, prob in decoded:
            if label.lower() in dangerous_labels:
                return float(prob)
        return 0.0
