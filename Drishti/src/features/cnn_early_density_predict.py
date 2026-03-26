import cv2
import torch
import numpy as np
import time
from collections import deque

# == CSRNet Model Definition/Loading ==
from torchvision import transforms

class CSRNet(torch.nn.Module):
    def __init__(self):
        super(CSRNet, self).__init__()
        from torchvision.models import vgg16
        self.frontend_feat = list(vgg16(pretrained=True).features.children())[:23]  # VGG-16 till conv4_3
        self.frontend = torch.nn.Sequential(*self.frontend_feat)
        # Dilation and backend: taken from CSRNet official
        self.backend = torch.nn.Sequential(
            torch.nn.Conv2d(512, 512, 3, padding=2, dilation=2), torch.nn.ReLU(inplace=True),
            torch.nn.Conv2d(512, 512, 3, padding=2, dilation=2), torch.nn.ReLU(inplace=True),
            torch.nn.Conv2d(512, 512, 3, padding=2, dilation=2), torch.nn.ReLU(inplace=True),
            torch.nn.Conv2d(512, 256, 3, padding=2, dilation=2), torch.nn.ReLU(inplace=True),
            torch.nn.Conv2d(256, 128, 3, padding=2, dilation=2), torch.nn.ReLU(inplace=True),
            torch.nn.Conv2d(128, 1, 1)
        )

    def forward(self, x):
        x = self.frontend(x)
        x = self.backend(x)
        return x

def load_model(weights_path=None, device='cpu'):
    model = CSRNet().to(device)
    model.eval()
    if weights_path:
        state = torch.load(weights_path, map_location=device)
        model.load_state_dict(state)
    return model

preprocess = transforms.Compose([
    transforms.ToPILImage(),
    transforms.Resize((480, 640)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

def get_frame_density(model, frame, device='cpu'):
    with torch.no_grad():
        img = preprocess(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).unsqueeze(0).to(device)
        density_map = model(img).squeeze(0).squeeze(0).cpu().numpy()
        return float(density_map.sum()), density_map

## === Time-series early prediction (Simple LSTM — can be swapped for ARIMA etc.) === ##
import torch.nn as nn
class SimpleLSTMPredictor(nn.Module):
    def __init__(self, history_len=30, pred_len=20):
        super().__init__()
        self.lstm = nn.LSTM(input_size=1, hidden_size=8, num_layers=1, batch_first=True)
        self.fc = nn.Linear(8, 1)
        self.history_len = history_len
        self.pred_len = pred_len
    def forward(self, sequence):
        # sequence: [B, history_len, 1]
        outputs, _ = self.lstm(sequence)
        out = outputs[:,-1,:]
        pred = self.fc(out)  # [B, 1]
        return pred.squeeze(-1)

# === Example usage === #
# python cnn_early_density_predict.py --video your_test_video.mp4 --predict_sec 20
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser("Early crowd density prediction using CSRNet+LSTM")
    parser.add_argument('--video', type=str, required=True)
    parser.add_argument('--weights', type=str, default=None, help='Path to CSRNet weights (leave empty for official VGG features only)')
    parser.add_argument('--device', type=str, default='cpu')
    parser.add_argument('--predict_sec', type=int, default=20, help='Lookahead seconds for prediction')
    args = parser.parse_args()

    cap = cv2.VideoCapture(args.video)
    device = torch.device(args.device)
    model = load_model(args.weights, device=device)

    pred_lstm = SimpleLSTMPredictor(history_len=30, pred_len=args.predict_sec).to(device)
    # NOTE: For demo, pred_lstm is untrained! To use for best effect, fine-tune it on real density curves.
    density_history = deque(maxlen=30)
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0: fps = 30
    print_interval = int(fps)
    while True:
        ret, frame = cap.read()
        if not ret: break
        density, dmap = get_frame_density(model, frame, device=device)
        density_history.append([density])
        if len(density_history) == 30:
            with torch.no_grad():
                pred_density = pred_lstm(torch.tensor(list(density_history), dtype=torch.float32).unsqueeze(0).to(device))
                # pred_density is density at about 20s in the future
            print(f"Current frame crowd: {density:.2f}, Predicted {args.predict_sec}s ahead: {pred_density.item():.2f}")
        # Display if wanted
        cv2.imshow('frame', frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break
    cap.release()
    cv2.destroyAllWindows()
