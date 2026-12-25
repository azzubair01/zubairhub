import io
import logging
import threading

import torch
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
from PIL import Image
from transformers import DetrForObjectDetection, DetrImageProcessor

from modules.utils.security import safe_load_image

# Suppress unnecessary model loading warnings
logging.getLogger("transformers.modeling_utils").setLevel(logging.ERROR)

# Curated accessible color palette for bounding boxes
BOX_PALETTE = [
    "#0D9488",  # Teal
    "#2563EB",  # Blue
    "#D97706",  # Amber
    "#DC2626",  # Red
    "#059669",  # Emerald
    "#EA580C",  # Orange
    "#0284C7",  # Sky
    "#BE185D",  # Rose
    "#4F46E5",  # Indigo
    "#65A30D",  # Lime
]


class DetrObjectDetection:
    """
    Thread-safe, stateless wrapper around pretrained DETR ResNet-50.
    Safe to share across concurrent Streamlit sessions via @st.cache_resource.
    """

    def __init__(self, model_name: str = "facebook/detr-resnet-50", threshold: float = 0.85):
        self.processor = DetrImageProcessor.from_pretrained(model_name)
        self.model = DetrForObjectDetection.from_pretrained(model_name)
        self.model.eval()
        self.threshold = threshold
        self._infer_lock = threading.Lock()

    def _extract_structured_detections(self, results, threshold: float) -> list[dict]:
        """Convert raw DETR results into clean, JSON-serializable detection records."""
        id2label = self.model.config.id2label
        records: list[dict] = []

        for result in results:
            keep = result["scores"] > threshold
            boxes = result["boxes"][keep].tolist()
            scores = result["scores"][keep].tolist()
            labels = result["labels"][keep].tolist()

            for score, box, label in zip(scores, boxes, labels):
                class_name = id2label.get(int(label), str(label))
                records.append({
                    "label": class_name,
                    "confidence": round(float(score), 4),
                    "box": [round(float(v), 1) for v in box],
                })

        records.sort(key=lambda r: r["confidence"], reverse=True)
        return records

    def _visualise_prediction(
        self,
        image: Image.Image,
        results,
        threshold: float,
    ) -> Image.Image:
        """
        Render bounding boxes and labels using Matplotlib's thread-safe
        object-oriented Figure/FigureCanvasAgg API (avoids global pyplot state).
        """
        img_w, img_h = image.size
        dpi = 120
        fig_w = max(8.0, min(14.0, img_w / dpi))
        fig_h = fig_w * (img_h / max(img_w, 1))

        fig = Figure(figsize=(fig_w, fig_h), dpi=dpi)
        canvas = FigureCanvasAgg(fig)
        ax = fig.add_subplot(111)
        ax.imshow(image)

        color_map: dict[int, str] = {}
        id2label = self.model.config.id2label

        for result in results:
            keep = result["scores"] > threshold
            boxes = result["boxes"][keep].tolist()
            scores = result["scores"][keep].tolist()
            labels = result["labels"][keep].tolist()

            for score, (xmin, ymin, xmax, ymax), label in zip(scores, boxes, labels):
                label_int = int(label)
                class_name = id2label.get(label_int, str(label_int))

                if label_int not in color_map:
                    color_map[label_int] = BOX_PALETTE[len(color_map) % len(BOX_PALETTE)]
                box_color = color_map[label_int]

                rect = FancyBboxPatch(
                    (xmin, ymin),
                    max(xmax - xmin, 1),
                    max(ymax - ymin, 1),
                    boxstyle="round,pad=0.0,rounding_size=4",
                    fill=False,
                    edgecolor=box_color,
                    linewidth=2.5,
                )
                ax.add_patch(rect)

                ax.text(
                    xmin,
                    max(ymin - 6, 4),
                    f" {class_name} {score * 100:.0f}% ",
                    fontsize=10,
                    fontweight="bold",
                    color="white",
                    verticalalignment="bottom",
                    bbox=dict(
                        facecolor=box_color,
                        edgecolor="none",
                        alpha=0.92,
                        boxstyle="round,pad=0.25",
                    ),
                )

        ax.axis("off")
        fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

        buf = io.BytesIO()
        canvas.print_png(buf)
        buf.seek(0)
        labeled_image = Image.open(buf).copy()
        buf.close()
        return labeled_image

    def detect_objects(
        self,
        uploaded_file: Image.Image,
        threshold: float | None = None,
    ) -> tuple[Image.Image, list[dict]]:
        """Run thread-safe, stateless object detection on an image."""
        active_threshold = self.threshold if threshold is None else float(threshold)

        # Ensure RGB copy and cap resolution to protect CPU/RAM on Streamlit Cloud
        if isinstance(uploaded_file, Image.Image):
            image = uploaded_file.convert("RGB")
            if max(image.width, image.height) > 1600:
                image = image.copy()
                image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        else:
            image = safe_load_image(uploaded_file, max_dim=1600)

        inputs = self.processor(images=image, return_tensors="pt")
        with self._infer_lock:
            with torch.no_grad():
                outputs = self.model(**inputs)

        target_sizes = torch.tensor([image.size[::-1]])  # (H, W)
        results = self.processor.post_process_object_detection(
            outputs,
            target_sizes=target_sizes,
            threshold=active_threshold,
        )

        labeled_image = self._visualise_prediction(image, results, active_threshold)
        records = self._extract_structured_detections(results, active_threshold)
        return labeled_image, records