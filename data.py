import torch
from torch.utils.data import Dataset
from PIL import Image
import pandas as pd
import os

class ArtworkDataset(Dataset):
    def __init__(self, csv_path, img_dir, transform=None):
        self.df = pd.read_csv(csv_path)
        self.img_dir = img_dir
        self.transform = transform
    
    def __len__(self):
        return len(self.df)
    
    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        
        img_path = os.path.join(self.img_dir, "{}.jpg".format(row['img']))
        image = Image.open(img_path).convert('RGB')
        if self.transform:
            image = self.transform(image)
        
        price = torch.tensor(row['log_price'], dtype=torch.float32)
        
        return image, price