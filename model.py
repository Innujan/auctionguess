import torch
import torch.nn as nn
from torchvision import models

class ArtPriceEstimator(nn.Module):
    def __init__(self, pretrained=True):
        super().__init__()
        
        # backbone pre-addestrato su ImageNet
        self.backbone = models.resnet18(pretrained=pretrained)
        
        # sostituisce l'ultimo layer:
        # invece di classificare 1000 classi, predice 1 valore (il prezzo)
        in_features = self.backbone.fc.in_features
        self.backbone.fc = nn.Sequential(
            nn.Linear(in_features, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 1)  # output singolo = prezzo stimato
        )
    
    def forward(self, x):
        return self.backbone(x).squeeze(1)
    
class MultimodalEstimator(nn.Module):
    def __init__(self, text_feature_dim=64):
        super().__init__()
        
        # ramo immagine
        backbone = models.resnet18(pretrained=True)
        self.image_branch = nn.Sequential(
            *list(backbone.children())[:-1]  # rimuove FC finale
        )
        
        # ramo testo (es. embedding artista one-hot o TF-IDF ridotto)
        self.text_branch = nn.Sequential(
            nn.Linear(text_feature_dim, 128),
            nn.ReLU()
        )
        
        # fusione
        self.head = nn.Sequential(
            nn.Linear(512 + 128, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 1)
        )
    
    def forward(self, image, text_features):
        img_emb = self.image_branch(image).squeeze(-1).squeeze(-1)
        txt_emb = self.text_branch(text_features)
        combined = torch.cat([img_emb, txt_emb], dim=1)
        return self.head(combined).squeeze(1)