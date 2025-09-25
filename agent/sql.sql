CREATE TABLE images (
    image_id INT AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    filepath TEXT NOT NULL,
    capture_date DATE NOT NULL
);
CREATE TABLE detections (
    detection_id INT AUTO_INCREMENT PRIMARY KEY,
    image_id INT NOT NULL,
    exists_cement_factory BOOLEAN NOT NULL,
    -- 如果有经纬度坐标，存两点（左上、右下），也可以后续扩展为四角点
    lon_min DOUBLE,
    lat_min DOUBLE,
    lon_max DOUBLE,
    lat_max DOUBLE,
    FOREIGN KEY (image_id) REFERENCES images(image_id)
);
CREATE TABLE cement_factories (
    factory_id INT AUTO_INCREMENT PRIMARY KEY,
    detection_id INT NOT NULL,
    factory_name VARCHAR(255),
    source VARCHAR(50) DEFAULT 'GaodeMCP',
    confidence FLOAT,
    FOREIGN KEY (detection_id) REFERENCES detections(detection_id)
);
CREATE TABLE ndvi_results (
    ndvi_id INT AUTO_INCREMENT PRIMARY KEY,
    image_id INT NOT NULL,
    mean_ndvi FLOAT,
    max_ndvi FLOAT,
    min_ndvi FLOAT,
    FOREIGN KEY (image_id) REFERENCES images(image_id)
);
