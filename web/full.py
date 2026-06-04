import sys
from Enigma import *
from detect_gender_implmentation import *
from Clustering import *
import csv
import os
import cv2
from Rating import *
from classifier import *

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# GENDER OF INPUT PHOTO

model_path = os.path.join(BASE_DIR, 'gender_detection_model_knn_k27.model')
clf = joblib.load(model_path)


def process_image_and_write_to_csv(image_path, output_csv):
    with open(output_csv, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        gender_label = detect_gender_from_photo(image_path)
        writer.writerow([os.path.basename(image_path), gender_label])


def add_random_ratings_if_missing(input_file_path, output_file_path):
    if os.path.exists(output_file_path):
        with open(output_file_path, 'r') as file:
            existing_rows = list(csv.reader(file))
        source_rows = load_data(input_file_path)
        if len(existing_rows) == len(source_rows) and all(len(row) >= 7 for row in existing_rows):
            return

    data = load_data(input_file_path)
    data_with_ratings = []

    for row in data:
        row_copy = row[:]
        if len(row_copy) < 7:
            row_copy.append(random.randint(1, 5))
        data_with_ratings.append(row_copy)

    save_data(output_file_path, data_with_ratings)


def main():
    if len(sys.argv) != 2:
        print("Usage: python script.py <image_path>")
        return

    input_image = sys.argv[1]
    output_csv = os.path.join(BASE_DIR, "gender.csv")
    process_image_and_write_to_csv(input_image, output_csv)
    print("Gender detection and CSV creation completed.")

    # CLOTHING REGION FOR INPUT PHOTO
    image = cv2.imread(input_image)
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    clothing_portion = extract_clothing_portion(image, gray_image)
    bordered_image_path = os.path.join(BASE_DIR, "bordered_portion.jpg")
    cv2.imwrite(bordered_image_path, clothing_portion)
    print("Clothing region extraction completed.")

    # COLOR EXTRACTION FOR INPUT PHOTO
    image_path_clustering = bordered_image_path
    detect_shirt_colors(image_path_clustering)
    output_file = os.path.join(BASE_DIR, 'input_color.csv')

    all_colors = detect_shirt_colors(image_path_clustering)
    for i in range(len(all_colors)):
        for j in range(1, len(all_colors[i])):
            for k in range(len(all_colors[i][j])):
                all_colors[i][j][k] = int(all_colors[i][j][k])

    int_colors = [[int(color) for color in colors] for _, colors in all_colors]
    np_colors = np.array(int_colors)

    with open(output_file, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['image', 'color1', 'color2',
                         'color3', 'color4', 'color5'])
        writer.writerow([input_image, np_colors[0], np_colors[1],
                         np_colors[2], np_colors[3], np_colors[4]])

    print("Output was given to:", output_file)

    # RATINGS

    input_file_path = os.path.join(BASE_DIR, "male.csv")
    output_file_path = os.path.join(BASE_DIR, "male_output.csv")

    add_random_ratings_if_missing(input_file_path, output_file_path)

    print(
        f"Random ratings have been successfully added to the dataset and saved to {output_file_path}.")

    input_file_path = os.path.join(BASE_DIR, "female.csv")
    output_file_path = os.path.join(BASE_DIR, "female_output.csv")

    add_random_ratings_if_missing(input_file_path, output_file_path)

    print(
        f"Random ratings have been successfully added to the dataset and saved to {output_file_path}.")

    # CLASSIFIER

    input_file = os.path.join(BASE_DIR, "input_color.csv")
    new_input = read_input(input_file)

    male_csv = os.path.join(BASE_DIR, "male_output.csv")
    female_csv = os.path.join(BASE_DIR, "female_output.csv")
    gender_file = os.path.join(BASE_DIR, "gender.csv")

    male_data = []
    with open(male_csv, 'r') as file:
        csv_reader_male = csv.reader(file)
        count = 0
        for row in csv_reader_male:
            if count > 0:
                male_data.append(row[0])
            count += 1

    female_data = []
    with open(female_csv, 'r') as file:
        csv_reader_female = csv.reader(file)
        count = 0
        for row in csv_reader_female:
            if count > 0:
                female_data.append(row[0])
            count += 1

    X_male, y_male, ratings_male = file_open(male_csv)
    X_female, y_female, ratings_female = file_open(female_csv)

    with open(gender_file, 'r') as file:
        csv_reader_gender = csv.reader(file)
        for row in csv_reader_gender:
            gender = int(row[1])

    # Determine which dataset to use based on gender
    if gender == 0:
        closest_labels = recommend(X_male, y_male, ratings_male, new_input)
    else:
        closest_labels = recommend(X_female, y_female, ratings_female, new_input)

    with open(os.path.join(BASE_DIR, "image_names.csv"), 'w', newline='') as csvfile:
        csv_writer = csv.writer(csvfile)
        csv_writer.writerows(map(lambda x: [x], closest_labels))

    print("Predicted labels for the three closest data points:", closest_labels)

    output_ratings = os.path.join(BASE_DIR, "male_ratings.csv")
    generate_ratings(male_csv, output_ratings)

    output_ratings = os.path.join(BASE_DIR, "female_ratings.csv")
    generate_ratings(female_csv, output_ratings)


if __name__ == "__main__":
    main()
