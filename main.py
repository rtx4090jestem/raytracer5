# --- MATEMATYKA (bez modułu math) ---

def sqrt(x):
    """Oblicza pierwiastek kwadratowy metodą Newtona-Raphsona."""
    if x <= 0:
        return 0.0
    guess = x / 2.0
    for _ in range(15):  # 15 iteracji zapewnia bardzo dobrą precyzję
        guess = 0.5 * (guess + x / guess)
    return guess

# --- OPERACJE NA WEKTORACH 3D (krotki x, y, z) ---

def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)

def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def normalize(v):
    length = sqrt(dot(v, v))
    if length == 0:
        return (0.0, 0.0, 0.0)
    return (v[0] / length, v[1] / length, v[2] / length)

def reflect(I, N):
    """Odbicie wektora padania I od normalnej N."""
    return sub(I, mul(N, 2.0 * dot(I, N)))

def clamp(x, min_val=0.0, max_val=1.0):
    if x < min_val: return min_val
    if x > max_val: return max_val
    return x

# --- OBIEKTY SCENY ---

class Sphere:
    def __init__(self, center, radius, color, reflectivity=0.2, specular=50):
        self.center = center
        self.radius = radius
        self.color = color              # (r, g, b) od 0.0 do 1.0
        self.reflectivity = reflectivity # 0.0 (mat) do 1.0 (lustro)
        self.specular = specular        # Połysk (wykładnik Phonga)

    def intersect(self, ray_origin, ray_dir):
        """Zwraca odległość t do punktu przecięcia lub None."""
        oc = sub(ray_origin, self.center)
        a = dot(ray_dir, ray_dir)
        b = 2.0 * dot(oc, ray_dir)
        c = dot(oc, oc) - self.radius * self.radius
        discriminant = b * b - 4 * a * c
        
        if discriminant < 0:
            return None
        
        sqrt_d = sqrt(discriminant)
        t1 = (-b - sqrt_d) / (2.0 * a)
        t2 = (-b + sqrt_d) / (2.0 * a)
        
        # Szukamy najbliższego przecięcia przed kamerą (z małym marginesem)
        if t1 > 0.001:
            return t1
        if t2 > 0.001:
            return t2
        return None

# --- DEFINICJA SCENY ---

spheres = [
    # Podłoga (gigantyczna kula pod spodem)
    Sphere((0, -1001, 0), 1000, (0.3, 0.3, 0.3), reflectivity=0.15, specular=10),
    # Czerwona kula
    Sphere((-1.2, 0.0, -4.0), 1.0, (0.9, 0.2, 0.2), reflectivity=0.35, specular=100),
    # Zielona kula
    Sphere((1.2, -0.3, -3.5), 0.7, (0.2, 0.9, 0.3), reflectivity=0.25, specular=30),
    # Niebieska kula (mocno lustrzana)
    Sphere((0.2, 0.8, -6.0), 1.5, (0.2, 0.4, 0.9), reflectivity=0.6, specular=200),
]

light_pos = (5.0, 5.0, -1.0)
background_color = (0.08, 0.1, 0.15) # Ciemne niebo

# --- SILNIK RAYTRACINGU ---

def trace_ray(ray_origin, ray_dir, depth=0):
    if depth > 3:  # Maksymalna liczba odbić lustrzanych
        return background_color

    closest_t = float('inf')
    hit_sphere = None

    # 1. Szukanie najbliższego obiektu na drodze promienia
    for sphere in spheres:
        t = sphere.intersect(ray_origin, ray_dir)
        if t is not None and t < closest_t:
            closest_t = t
            hit_sphere = sphere

    if hit_sphere is None:
        return background_color

    # 2. Punkt trafienia i wektor normalny powierzchni
    hit_point = add(ray_origin, mul(ray_dir, closest_t))
    normal = normalize(sub(hit_point, hit_sphere.center))
    light_dir = normalize(sub(light_pos, hit_point))
    view_dir = normalize(mul(ray_dir, -1.0))

    # 3. Sprawdzanie cienia (Shadow ray)
    in_shadow = False
    shadow_origin = add(hit_point, mul(normal, 0.001)) # Przesunięcie, by uniknąć self-shadowing
    dist_to_light = sqrt(dot(sub(light_pos, hit_point), sub(light_pos, hit_point)))
    
    for sphere in spheres:
        t = sphere.intersect(shadow_origin, light_dir)
        if t is not None and t < dist_to_light:
            in_shadow = True
            break

    # 4. Oświetlenie (Ambient + Diffuse + Specular)
    ambient = 0.15
    diffuse = 0.0
    specular = 0.0

    if not in_shadow:
        diffuse = max(0.0, dot(normal, light_dir))
        if diffuse > 0 and hit_sphere.specular > 0:
            reflect_dir = reflect(mul(light_dir, -1.0), normal)
            spec_angle = max(0.0, dot(reflect_dir, view_dir))
            specular = spec_angle ** hit_sphere.specular

    # Obliczanie koloru lokalnego
    r = hit_sphere.color[0] * (ambient + diffuse) + specular
    g = hit_sphere.color[1] * (ambient + diffuse) + specular
    b = hit_sphere.color[2] * (ambient + diffuse) + specular
    local_color = (r, g, b)

    # 5. Odbicia lustrzane (rekurencja)
    refl = hit_sphere.reflectivity
    if refl > 0:
        reflect_dir = reflect(ray_dir, normal)
        reflect_origin = add(hit_point, mul(normal, 0.001))
        refl_color = trace_ray(reflect_origin, reflect_dir, depth + 1)
        
        r = local_color[0] * (1.0 - refl) + refl_color[0] * refl
        g = local_color[1] * (1.0 - refl) + refl_color[1] * refl
        b = local_color[2] * (1.0 - refl) + refl_color[2] * refl
        return (r, g, b)

    return local_color

# --- RENDEROWANIE I ZAPIS DO PLIKU PPM ---

def render(width=400, height=300, filename="render.ppm"):
    aspect_ratio = width / height
    camera_origin = (0.0, 0.2, 1.0)
    
    print(f"Renderowanie {width}x{height} pikseli...")
    
    # Zapis w formacie P3 (czysty tekst ASCII)
    with open(filename, "w") as f:
        f.write(f"P3\n{width} {height}\n255\n")
        
        for y in range(height):
            # Przeskalowanie współrzędnych Y do zakresu [-1, 1]
            v = 1.0 - 2.0 * (y + 0.5) / height
            for x in range(width):
                # Przeskalowanie współrzędnych X z uwzględnieniem proporcji ekranu
                u = (2.0 * (x + 0.5) / width - 1.0) * aspect_ratio
                
                ray_dir = normalize((u, v, -1.5)) # -1.5 działa jak ogniskowa (FOV)
                color = trace_ray(camera_origin, ray_dir)
                
                # Konwersja koloru [0.0, 1.0] na [0, 255]
                r = int(clamp(color[0]) * 255)
                g = int(clamp(color[1]) * 255)
                b = int(clamp(color[2]) * 255)
                
                f.write(f"{r} {g} {b} ")
            f.write("\n")
            
    print(f"Gotowe! Obraz zapisano jako {filename}")

if __name__ == "__main__":
    render(400, 300, "render.ppm")
