import io
import logging
import numpy as np
import torch
from PIL import Image
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch
from transformers import DetrImageProcessor, DetrForObjectDetection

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
    def __init__(self, model_name: str = "facebook/detr-resnet-50", threshold: float = 0.85):
        # Load the pretrained DETR model and processor
        self.processor = DetrImageProcessor.from_pretrained(model_name)
        self.model = DetrForObjectDetection.from_pretrained(model_name)
        self.threshold = threshold

    def load_image(self, uploaded_file: Image.Image) -> Image.Image:
        # Open the image and convert it to RGB
        self.raw_image = uploaded_file
        self.image = uploaded_file.convert("RGB")
        return self.image

    def preprocess_image(self):
        # Preprocess the image
        self.inputs = self.processor(images=self.image, return_tensors="pt")
        return self.inputs

    def run_inference(self):
        # Perform inference
        self.model.eval()
        with torch.no_grad():
            self.outputs = self.model(**self.inputs)
        return self.outputs

    def process_outputs(self, threshold: float | None = None):
        # Process model outputs with optional runtime threshold override
        active_threshold = self.threshold if threshold is None else threshold
        target_sizes = torch.tensor([self.image.size[::-1]])  # Original image size (H, W)
        self.results = self.processor.post_process_object_detection(
            self.outputs,
            target_sizes=target_sizes,
            threshold=active_threshold,
        )
        return self.results

    def extract_structured_detections(self, results, threshold: float | None = None) -> list[dict]:
        """Convert raw DETR results into clean, JSON-serializable detection records."""
        active_threshold = self.threshold if threshold is None else threshold
        id2label = self.model.config.id2label
        records: list[dict] = []

        for result in results:
            keep = result["scores"] > active_threshold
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

    def visualise_prediction(self, results, threshold: float | None = None) -> Image.Image:
        """
        Generate and return the image with crisp bounding boxes and labels
        overlaid on top of the original image.
        """
        active_threshold = self.threshold if threshold is None else threshold
        img_w, img_h = self.image.size
        dpi = 120
        fig_w = max(8.0, min(14.0, img_w / dpi))
        fig_h = fig_w * (img_h / max(img_w, 1))

        fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=dpi)
        ax.imshow(self.image)
        color_map: dict[int, str] = {}
        id2label = self.model.config.id2label

        for result in results:
            keep = result["scores"] > active_threshold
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
        plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

        buf = io.BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight", pad_inches=0)
        buf.seek(0)
        labeled_image = Image.open(buf).copy()
        buf.close()
        plt.close(fig)
        return labeled_image

    def detect_objects(self, uploaded_file: Image.Image, threshold: float | None = None):
        self.load_image(uploaded_file)
        self.preprocess_image()
        self.run_inference()
        self.process_outputs(threshold=threshold)
        labeled_image = self.visualise_prediction(self.results, threshold=threshold)
        records = self.extract_structured_detections(self.results, threshold=threshold)

        return labeled_image, records