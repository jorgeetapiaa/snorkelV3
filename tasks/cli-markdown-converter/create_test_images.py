#!/usr/bin/env python3
"""Create simple test images for the markdown converter task."""

from PIL import Image, ImageDraw, ImageFont
import os

# Create images directory
images_dir = "data/notes/images"
os.makedirs(images_dir, exist_ok=True)

def create_simple_image(filename, text, size=(400, 300), bg_color=(200, 220, 255)):
    """Create a simple colored image with text."""
    img = Image.new('RGB', size, color=bg_color)
    draw = ImageDraw.Draw(img)
    
    # Draw text in the center
    try:
        # Try to use a default font
        font = ImageFont.load_default()
    except Exception:
        font = None
    
    # Calculate text position (approximate center)
    text_bbox = draw.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]
    
    x = (size[0] - text_width) // 2
    y = (size[1] - text_height) // 2
    
    draw.text((x, y), text, fill=(0, 0, 0), font=font)
    
    # Save image
    filepath = os.path.join(images_dir, filename)
    img.save(filepath)
    print(f"Created: {filepath}")

# Create test images
create_simple_image("client-server.png", "Client-Server\nArchitecture", bg_color=(200, 220, 255))
create_simple_image("p2p-network.png", "P2P Network\nTopology", bg_color=(220, 255, 200))
create_simple_image("microservices-arch.png", "Microservices\nArchitecture", bg_color=(255, 220, 200))
create_simple_image("paxos-flow.png", "Paxos Algorithm\nMessage Flow", bg_color=(255, 200, 220))
create_simple_image("raft-election.png", "Raft Leader\nElection", bg_color=(220, 200, 255))

print("\nAll test images created successfully!")

