import csv, random, sys
import torch, torch.nn as nn
from PIL import Image
from torchvision import models, transforms as T


saved = torch.load("models/best_model.pt", map_location="cpu")
classes = saved["classes"]
model = models.efficientnet_b0(weights=None)
model.classifier[1] = nn.Linear(model.classifier[1].in_features, len(classes))
model.load_state_dict(saved["model"])
model.eval()


tf = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(),
                T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])


if len(sys.argv) > 1:
    path = sys.argv[1]
else:  
    with open("data/ham10000/test.csv", newline="", encoding="utf-8") as f:
        row = random.choice(list(csv.DictReader(f)))
    path = row["path"]
    print("True answer:", row["label"])


with torch.no_grad():
    probs = model(tf(Image.open(path).convert("RGB")).unsqueeze(0)).softmax(1)[0]
print("Image:", path)
for p, c in sorted(zip(probs.tolist(), classes), reverse=True)[:3]:
    print(f"{c:6} {p:.1%}")