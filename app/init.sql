CREATE TABLE flights (
  id INT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(8) NOT NULL UNIQUE,
  origin CHAR(3) NOT NULL,
  destination CHAR(3) NOT NULL,
  departure DATETIME NOT NULL,
  seats INT UNSIGNED NOT NULL
);
CREATE TABLE passengers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  document VARCHAR(20) NOT NULL UNIQUE,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(120) NOT NULL
);
CREATE TABLE bookings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  flight_id INT NOT NULL,
  passenger_id INT NOT NULL,
  UNIQUE (flight_id, passenger_id),
  FOREIGN KEY (flight_id) REFERENCES flights(id),
  FOREIGN KEY (passenger_id) REFERENCES passengers(id)
);
INSERT INTO flights (code, origin, destination, departure, seats) VALUES
 ('LAB101','PTY','MIA','2027-01-15 08:30',40),
 ('LAB202','PTY','BOG','2027-01-16 13:10',25),
 ('LAB303','PTY','MEX','2027-01-18 06:45',30),
 ('LAB304','PTY','SJO','2027-01-23 16:45',20),
 ('LAB405','PTY','MAD','2027-01-20 19:00',2);
