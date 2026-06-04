import csv
import numpy as np

def file_open(file):
    outs = []
    ratings = []
    c1 = []
    c2 = []
    c3 = []

    with open(file, 'r') as file:
        csv_reader = csv.reader(file)
        
        for row in csv_reader:
            
            outs.append(row[0])
            ratings.append(int(row[6]))
            cc1 = row[1].strip('[]').split()
            c1.append([int(element) for element in cc1])
            cc2 = row[2].strip('[]').split()
            c2.append([int(element) for element in cc2])
            cc3 = row[3].strip('[]').split()
            c3.append([int(element) for element in cc3])
        

    outs = np.array(outs)
    ratings = np.array(ratings)
    c1 = np.array(c1)
    c2 = np.array(c2)
    c3 = np.array(c3)

    X = np.hstack((c1, c2, c3))
    y = np.array(outs)
    
    return X,y,ratings

def recommend(X, y, ratings, new_input):
    if len(X) == 0:
        return np.array([])

    distances = np.array([cal_dis(new_input, x) for x in X], dtype=float)
    safe_ratings = np.clip(ratings.astype(float), 1.0, None)
    weighted_distances = distances / safe_ratings

    closest_indices_dist = np.argsort(weighted_distances)[:5]
    closest_indices_ratings = np.argsort(-safe_ratings)[:5]

    selected_indices = []
    for idx in np.concatenate((closest_indices_dist, closest_indices_ratings)):
        idx = int(idx)
        if idx not in selected_indices:
            selected_indices.append(idx)

    if len(selected_indices) < min(10, len(y)):
        remaining = [idx for idx in np.argsort(weighted_distances) if int(idx) not in selected_indices]
        for idx in remaining:
            selected_indices.append(int(idx))
            if len(selected_indices) >= min(10, len(y)):
                break

    closest_labels = y[selected_indices]

    return closest_labels
        

def cal_dis(inp1, inp2):
    inp1 = np.array(inp1, dtype=int)
    d_x = np.sqrt((inp1[0][0] - inp2[0])**2 + (inp1[0][1] - inp2[1])**2 + (inp1[0][2] - inp2[2])**2)
    d_y = np.sqrt((inp1[0][3] - inp2[3])**2 + (inp1[0][4] - inp2[4])**2 + (inp1[0][5] - inp2[5])**2)
    d_z = np.sqrt((inp1[0][6] - inp2[6])**2 + (inp1[0][7] - inp2[7])**2 + (inp1[0][8] - inp2[8])**2)
    dis = np.sqrt(d_x**2 + d_y**2 + d_z**2)
    return dis


def read_input(file):
    new1 = []
    new2 = []
    new3 = []
    new4 = []
    new5 = []
    new_input = []
    with open(file, 'r') as file:
        csv_reader_input = csv.reader(file)
        count = 0
        for row in csv_reader_input:
            if count > 0:
                newi_1 = row[1].strip('[]').split()
                new1.append([int(element) for element in newi_1])
                newi_2 = row[2].strip('[]').split()
                new2.append([int(element) for element in newi_2])
                newi_3 = row[3].strip('[]').split()
                new3.append([int(element) for element in newi_3])
                newi_4 = row[4].strip('[]').split()
                new4.append([int(element) for element in newi_4])
                newi_5 = row[5].strip('[]').split()
                new5.append([int(element) for element in newi_5])
            count += 1


    new_input= np.hstack((new1,new2,new3,new4,new5))
    
    return new_input



def generate_ratings(file, output_ratings):
    ratings = []
    image_path = []
    
    with open(file, 'r') as file:
        csv_reader_ratings = csv.reader(file)
        for row in csv_reader_ratings:
            ratings.append(int(row[6]))
            image_path.append(row[0])
            
    with open(output_ratings, 'w', newline='') as csvfile:
        csv_writer = csv.writer(csvfile)
        for path, rating in zip(image_path, ratings):
            csv_writer.writerow([path, rating])
            
