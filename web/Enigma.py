import os
import cv2
import numpy as np
from scipy.signal import convolve2d

FACE_CASCADE = cv2.CascadeClassifier(
    os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
)


def rgb_to_grayscale(image_array):
    luminance = np.dot(image_array[..., :3], [0.299, 0.587, 0.114])
    grayscale_array = luminance.astype(np.uint8)
    return grayscale_array


def apply_gaussian_blur(image):
    # Define the Gaussian blur kernel
    kernel = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]]) / 16

    # Apply convolution using NumPy's convolve function
    blurred_image = np.zeros_like(image, dtype=float)
    blurred_image = np.convolve(
        image.flatten(), kernel.flatten(), mode='same').reshape(image.shape)

    return blurred_image.astype(np.uint8)


def gaussian_kernel(kernel_size, sigma):
    kernel_range = np.arange(-(kernel_size // 2), kernel_size // 2 + 1)
    kernel = np.exp(-0.5 * (kernel_range ** 2) / sigma ** 2)
    kernel = kernel / np.sum(kernel)
    return kernel


def sobelx(image):
    # Sobel X operator
    kernel_x = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])

    # Apply convolution using NumPy's convolve function
    gradient_x = convolve2d(image, kernel_x, mode='same', boundary='wrap')

    sobel_x_image = np.zeros_like(image)
    sobel_x_image = np.convolve(
        image.flatten(), kernel_x.flatten(), mode='same').reshape(image.shape)

    return gradient_x.astype(np.uint8), sobel_x_image.astype(np.uint8)


def sobely(image):
    # Sobel Y operator
    kernel_y = np.array([[1, 2, 1], [0, 0, 0], [-1, -2, -1]])

    # Apply convolution using NumPy's convolve function
    gradient_y = convolve2d(image, kernel_y, mode='same', boundary='wrap')

    return gradient_y.astype(np.uint8)


def sobel_filter(image):
    kernel_x = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
    kernel_y = np.array([[1, 2, 1], [0, 0, 0], [-1, -2, -1]])

    gradient_x = convolve2d(image, kernel_x, mode='same', boundary='wrap')
    gradient_y = convolve2d(image, kernel_y, mode='same', boundary='wrap')

    gradient_magnitude = np.sqrt(gradient_x**2 + gradient_y**2)
    gradient_direction = np.arctan2(gradient_y, gradient_x)

    return gradient_magnitude, gradient_direction


def non_maximum_suppression(magnitude, direction):
    angle = np.degrees(direction) % 180
    suppressed = np.zeros_like(magnitude)

    for i in range(1, magnitude.shape[0] - 1):
        for j in range(1, magnitude.shape[1] - 1):
            if (0 <= angle[i, j] < 22.5) or (157.5 <= angle[i, j] <= 180):
                neighbor_pixels = [magnitude[i, j+1], magnitude[i, j-1]]
            elif 22.5 <= angle[i, j] < 67.5:
                neighbor_pixels = [magnitude[i+1, j-1], magnitude[i-1, j+1]]
            elif 67.5 <= angle[i, j] < 112.5:
                neighbor_pixels = [magnitude[i+1, j], magnitude[i-1, j]]
            else:
                neighbor_pixels = [magnitude[i+1, j+1], magnitude[i-1, j-1]]

            if magnitude[i, j] >= max(neighbor_pixels):
                suppressed[i, j] = magnitude[i, j]

    return suppressed


def hysteresis_thresholding(image, low_threshold_ratio=0, high_threshold_ratio=0.039):
    high_threshold = np.max(image) * high_threshold_ratio
    low_threshold = high_threshold * low_threshold_ratio

    strong_edges_row, strong_edges_col = np.where(image >= high_threshold)
    weak_edges_row, weak_edges_col = np.where(
        (image >= low_threshold) & (image < high_threshold))

    output_image = np.zeros_like(image, dtype=np.uint8)
    output_image[strong_edges_row, strong_edges_col] = 255
    output_image[weak_edges_row, weak_edges_col] = 20  # Weak edges
    return output_image


def adjust_pixel_values(image):
    # Thresholding to adjust pixel values
    adjusted_img = np.where(image < 50, 0, np.where(image > 200, 255, image))

    return adjusted_img


def extract_bordered_portion(image, edges, gray):
    height, width = edges.shape[:2]
    top, bottom, left, right = height, 0, width, 0

    # Iterate over the top border
    for y in range(height):
        if edges[y, :].any():  # Check if any edge pixel is present in the row
            top = y
            break

    # Iterate over the bottom border
    for y in range(height - 1, -1, -1):
        if edges[y, :].any():
            bottom = y
            break

    # Iterate over the left border
    for x in range(width):
        if edges[:, x].any():  # Check if any edge pixel is present in the column
            left = x
            break

    # Iterate over the right border
    for x in range(width - 1, -1, -1):
        if edges[:, x].any():
            right = x
            break

    # Cut the bordered portion using the detected borders from the original image
    bordered_portion = image[top:bottom+1, left:right+1]

    return bordered_portion


def detect_primary_face(gray_image):
    faces = FACE_CASCADE.detectMultiScale(
        gray_image,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(40, 40),
    )
    if len(faces) == 0:
        return None

    return max(faces, key=lambda face: face[2] * face[3])


def clamp_box(x1, y1, x2, y2, width, height):
    x1 = max(0, min(int(x1), width - 1))
    y1 = max(0, min(int(y1), height - 1))
    x2 = max(x1 + 1, min(int(x2), width))
    y2 = max(y1 + 1, min(int(y2), height))
    return x1, y1, x2, y2


def fallback_torso_box(width, height):
    x1 = int(width * 0.2)
    x2 = int(width * 0.8)
    y1 = int(height * 0.28)
    y2 = int(height * 0.88)
    return clamp_box(x1, y1, x2, y2, width, height)


def torso_box_from_face(face, width, height):
    x, y, w, h = face
    x1 = x - 0.9 * w
    x2 = x + 1.9 * w
    y1 = y + 1.15 * h
    y2 = y + 4.8 * h
    return clamp_box(x1, y1, x2, y2, width, height)


def refine_clothing_box(roi_image, roi_gray):
    blurred = cv2.GaussianBlur(roi_gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 40, 140)
    kernel = np.ones((5, 5), np.uint8)
    edges = cv2.dilate(edges, kernel, iterations=1)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    roi_h, roi_w = roi_gray.shape[:2]
    roi_area = roi_h * roi_w
    best_rect = None
    best_score = 0

    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area = w * h
        if area < roi_area * 0.04:
            continue

        center_y = y + h / 2
        vertical_bias = center_y / max(roi_h, 1)
        horizontal_center = abs((x + w / 2) - (roi_w / 2)) / max(roi_w / 2, 1)
        score = area * (0.65 + vertical_bias) * (1.15 - min(horizontal_center, 1))

        if score > best_score:
            best_score = score
            best_rect = (x, y, x + w, y + h)

    return best_rect


def extract_clothing_portion(image, gray_image):
    height, width = gray_image.shape[:2]
    face = detect_primary_face(gray_image)

    if face is not None:
        x1, y1, x2, y2 = torso_box_from_face(face, width, height)
    else:
        x1, y1, x2, y2 = fallback_torso_box(width, height)

    roi_image = image[y1:y2, x1:x2]
    roi_gray = gray_image[y1:y2, x1:x2]
    refined_box = refine_clothing_box(roi_image, roi_gray)

    if refined_box is not None:
        rx1, ry1, rx2, ry2 = refined_box
        pad_x = int((rx2 - rx1) * 0.08)
        pad_y = int((ry2 - ry1) * 0.08)
        rx1 = max(0, rx1 - pad_x)
        ry1 = max(0, ry1 - pad_y)
        rx2 = min(roi_image.shape[1], rx2 + pad_x)
        ry2 = min(roi_image.shape[0], ry2 + pad_y)
        roi_image = roi_image[ry1:ry2, rx1:rx2]

    if roi_image.size == 0:
        return image

    trim_top = int(roi_image.shape[0] * 0.08)
    if trim_top > 0 and trim_top < roi_image.shape[0]:
        roi_image = roi_image[trim_top:, :]

    return roi_image

def canny(gray_image,t1,t2):
    blurred_image = apply_gaussian_blur(gray_image)
    kernel_size = 5
    sigma = 0.3 * ((kernel_size - 1) * 0.5 - 1) + 0.8
    kernel = gaussian_kernel(kernel_size, sigma)
    gaussian_mask = np.outer(kernel, kernel.transpose())
    # Apply Gaussian blur using kernel convolution
    blurred_single_channel = convolve2d(
        gray_image, gaussian_mask, mode='same', boundary='wrap')
    blurred = blurred_single_channel.astype(np.uint8)

    grad_mag, grad_ang = sobel_filter(blurred)
    thresholdl = t1
    thresholdh = t2
    
    border_mask = (thresholdh>grad_mag > thresholdl).astype(np.uint8)
    
    hue = (grad_ang + np.pi) / (2 * np.pi)
    hue[hue > 1] -= 1
    hue_scaled = np.uint8(hue * 255)
    hsv_image = np.zeros((grad_mag.shape[0], grad_mag.shape[1], 3), dtype=np.uint8)
    hsv_image[..., 0] = hue_scaled
    hsv_image[..., 1] = 255
    hsv_image[..., 2] = 255 * border_mask
    rgb_image = cv2.cvtColor(hsv_image, cv2.COLOR_HSV2RGB)
    # ### Thresholded suppression
    magnitude_suppressed = non_maximum_suppression(grad_mag, grad_ang)
    # ### Connecting edges
    edges = hysteresis_thresholding(magnitude_suppressed)
    # ### enhancing
    enhanced = adjust_pixel_values(edges)
