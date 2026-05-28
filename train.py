import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import transforms
from data import ArtworkDataset
from model import ArtPriceEstimator

# trasformazioni immagine
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],  # valori standard ImageNet
        std=[0.229, 0.224, 0.225]
    )
])

# dataset e dataloader
train_dataset = ArtworkDataset('data/splits/train.csv', 
                                'data/processed/', transform)
val_dataset   = ArtworkDataset('data/splits/val.csv',   
                                'data/processed/', transform)

train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
val_loader   = DataLoader(val_dataset,   batch_size=32, shuffle=False)

# modello, loss, ottimizzatore
model = ArtPriceEstimator(pretrained=True)
criterion = nn.MSELoss()  # o nn.L1Loss() per MAE
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)

# training loop
for epoch in range(20):
    model.train()
    train_loss = 0
    
    for images, prices in train_loader:
        optimizer.zero_grad()
        predictions = model(images)
        loss = criterion(predictions, prices)
        loss.backward()
        optimizer.step()
        train_loss += loss.item()
    
    # validazione
    model.eval()
    val_loss = 0
    with torch.no_grad():
        for images, prices in val_loader:
            predictions = model(images)
            val_loss += criterion(predictions, prices).item()
    
    print(f"Epoch {epoch+1} | "
          f"Train Loss: {train_loss/len(train_loader):.4f} | "
          f"Val Loss: {val_loss/len(val_loader):.4f}")
    
    # salva checkpoint
    torch.save(model.state_dict(), f'checkpoints/epoch_{epoch+1}.pth')