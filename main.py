from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import math
import random
import time
import cmath

app = FastAPI(title="Quantum Crypto Simulator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Models ───────────────────────────────────────────────────────────────────

class ShorRequest(BaseModel):
    n: int  # number to factor

class GroverRequest(BaseModel):
    database_size: int
    target: int

class RSARequest(BaseModel):
    p: int
    q: int
    message: int

class AESRequest(BaseModel):
    key_bits: int  # 128, 192, or 256

# ─── Helpers ──────────────────────────────────────────────────────────────────

def gcd(a, b):
    while b:
        a, b = b, a % b
    return a

def power_mod(base, exp, mod):
    return pow(base, exp, mod)

def quantum_period_finding(a, n):
    """Simulate quantum period finding (classically)."""
    steps = []
    r = 1
    x = a % n
    visited = {1: 0}
    while True:
        x = (x * a) % n
        r += 1
        if x in visited:
            break
        visited[x] = r
        if r > 10000:
            break
    steps.append({"step": "Period Finding", "detail": f"Period r = {r} for a={a}, N={n}"})
    return r, steps

def shor_algorithm(n):
    """Classical simulation of Shor's Algorithm."""
    steps = []
    t_start = time.time()

    steps.append({"step": "Input", "detail": f"N = {n} to factor"})

    # Check trivial cases
    if n % 2 == 0:
        return {"factors": [2, n // 2], "steps": steps, "classical_time_ms": round((time.time()-t_start)*1000,2), "quantum_time_ms": 0.01, "success": True}

    # Check perfect powers
    for k in range(2, int(math.log2(n)) + 1):
        root = round(n ** (1/k))
        for r in [root-1, root, root+1]:
            if r > 1 and r**k == n:
                steps.append({"step": "Perfect Power", "detail": f"{n} = {r}^{k}"})
                return {"factors": [r, r], "steps": steps, "classical_time_ms": round((time.time()-t_start)*1000,2), "quantum_time_ms": 0.01, "success": True}

    steps.append({"step": "Choose Random a", "detail": "Pick random a in [2, N-1]"})

    attempts = 0
    for _ in range(50):
        a = random.randint(2, n - 1)
        attempts += 1
        g = gcd(a, n)
        steps.append({"step": f"Attempt {attempts}", "detail": f"a = {a}, gcd({a},{n}) = {g}"})

        if g > 1:
            factor1 = g
            factor2 = n // g
            steps.append({"step": "Factor Found (GCD)", "detail": f"Factors: {factor1} × {factor2}"})
            return {"factors": [factor1, factor2], "steps": steps,
                    "classical_time_ms": round((time.time()-t_start)*1000, 2),
                    "quantum_time_ms": round(math.log2(n)**3 * 0.001, 4), "success": True}

        # Period finding
        steps.append({"step": "Quantum Period Finding", "detail": f"Hadamard + QFT on superposition of |x⟩|a^x mod N⟩"})
        r, period_steps = quantum_period_finding(a, n)
        steps.extend(period_steps)

        if r % 2 != 0:
            steps.append({"step": "Odd Period", "detail": f"r={r} is odd, retry"})
            continue

        x = power_mod(a, r // 2, n)
        if x == n - 1:
            steps.append({"step": "Trivial Square Root", "detail": "x ≡ -1 mod N, retry"})
            continue

        f1 = gcd(x - 1, n)
        f2 = gcd(x + 1, n)
        steps.append({"step": "Extract Factors", "detail": f"gcd({x}-1, {n})={f1}, gcd({x}+1, {n})={f2}"})

        if f1 > 1 and f1 < n:
            steps.append({"step": "✓ Success", "detail": f"Factors: {f1} × {n//f1}"})
            return {"factors": sorted([f1, n // f1]), "steps": steps,
                    "classical_time_ms": round((time.time()-t_start)*1000, 2),
                    "quantum_time_ms": round(math.log2(n)**3 * 0.001, 4), "success": True}
        if f2 > 1 and f2 < n:
            steps.append({"step": "✓ Success", "detail": f"Factors: {f2} × {n//f2}"})
            return {"factors": sorted([f2, n // f2]), "steps": steps,
                    "classical_time_ms": round((time.time()-t_start)*1000, 2),
                    "quantum_time_ms": round(math.log2(n)**3 * 0.001, 4), "success": True}

    return {"factors": None, "steps": steps, "classical_time_ms": round((time.time()-t_start)*1000, 2),
            "quantum_time_ms": 0, "success": False}

def grover_algorithm(db_size, target):
    """Simulate Grover's algorithm."""
    steps = []
    t_start = time.time()

    n_qubits = math.ceil(math.log2(db_size)) if db_size > 1 else 1
    optimal_iterations = math.floor(math.pi / 4 * math.sqrt(db_size))

    steps.append({"step": "Initialize", "detail": f"|ψ⟩ = H⊗n|0⟩  — uniform superposition over {db_size} states"})
    steps.append({"step": "Qubits", "detail": f"n = {n_qubits} qubits needed to represent {db_size} states"})
    steps.append({"step": "Optimal Iterations", "detail": f"√N ≈ {optimal_iterations} Grover iterations"})

    amplitudes = [1/math.sqrt(db_size)] * db_size
    iterations_data = []

    for i in range(optimal_iterations):
        # Oracle: flip target amplitude
        amplitudes[target] = -amplitudes[target]
        # Diffusion: inversion about mean
        mean_amp = sum(amplitudes) / len(amplitudes)
        amplitudes = [2 * mean_amp - a for a in amplitudes]
        prob_target = amplitudes[target] ** 2
        steps.append({"step": f"Iteration {i+1}", "detail": f"Oracle + Diffusion. P(target) = {prob_target:.4f}"})
        iterations_data.append({"iteration": i+1, "probability": round(prob_target, 4)})

    final_prob = amplitudes[target] ** 2
    classical_checks = db_size / 2
    quantum_checks = optimal_iterations

    return {
        "target": target,
        "db_size": db_size,
        "iterations": optimal_iterations,
        "final_probability": round(final_prob, 4),
        "classical_checks": classical_checks,
        "quantum_checks": quantum_checks,
        "speedup": round(classical_checks / max(quantum_checks, 1), 2),
        "steps": steps,
        "iterations_data": iterations_data,
        "classical_time_ms": round((time.time()-t_start)*1000, 2),
        "quantum_time_ms": round(math.sqrt(db_size) * 0.01, 4)
    }

def generate_circuit_data(algo: str, n: int):
    """Generate quantum circuit visualization data."""
    if algo == "shor":
        n_qubits = min(max(4, math.ceil(math.log2(n)) * 2), 12)
        gates = []
        # First register: Hadamard on all qubits
        for q in range(n_qubits // 2):
            gates.append({"type": "H", "qubit": q, "time": 0})
        # Controlled-U gates
        for q in range(n_qubits // 2):
            gates.append({"type": "CU", "qubit": q, "target": n_qubits // 2, "time": q + 1})
        # QFT
        for q in range(n_qubits // 2):
            gates.append({"type": "QFT", "qubit": q, "time": n_qubits // 2 + q + 1})
        # Measure
        for q in range(n_qubits // 2):
            gates.append({"type": "M", "qubit": q, "time": n_qubits + 1})
        return {"qubits": n_qubits, "gates": gates}
    else:  # grover
        n_qubits = min(math.ceil(math.log2(n)) if n > 1 else 1, 8)
        gates = []
        for q in range(n_qubits):
            gates.append({"type": "H", "qubit": q, "time": 0})
        iterations = min(math.floor(math.pi / 4 * math.sqrt(n)), 5)
        for i in range(iterations):
            # Oracle
            for q in range(n_qubits):
                gates.append({"type": "Oracle", "qubit": q, "time": i * 2 + 1})
            # Diffusion
            for q in range(n_qubits):
                gates.append({"type": "Diff", "qubit": q, "time": i * 2 + 2})
        for q in range(n_qubits):
            gates.append({"type": "M", "qubit": q, "time": iterations * 2 + 1})
        return {"qubits": n_qubits, "gates": gates}

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "Quantum Crypto Simulator API running"}

@app.post("/api/shor")
def run_shor(req: ShorRequest):
    if req.n < 4 or req.n > 9999:
        return {"error": "N must be between 4 and 9999"}
    result = shor_algorithm(req.n)
    result["circuit"] = generate_circuit_data("shor", req.n)
    return result

@app.post("/api/grover")
def run_grover(req: GroverRequest):
    if req.database_size < 2 or req.database_size > 1048576:
        return {"error": "Database size must be between 2 and 1,048,576"}
    if req.target < 0 or req.target >= req.database_size:
        return {"error": "Target must be within database size"}
    result = grover_algorithm(req.database_size, req.target)
    result["circuit"] = generate_circuit_data("grover", req.database_size)
    return result

@app.post("/api/rsa")
def demo_rsa(req: RSARequest):
    p, q, m = req.p, req.q, req.message
    n = p * q
    phi = (p - 1) * (q - 1)
    e = 65537
    # Find valid e
    while gcd(e, phi) != 1:
        e += 2
    # Compute d (modular inverse)
    d = pow(e, -1, phi)
    encrypted = power_mod(m, e, n)
    decrypted = power_mod(encrypted, d, n)

    bits = math.ceil(math.log2(n)) if n > 1 else 1
    classical_ops = math.exp(1.9 * (bits ** (1/3)) * (math.log(bits) ** (2/3)))
    quantum_ops = bits ** 3

    return {
        "n": n, "e": e, "d": d, "phi": phi,
        "encrypted": encrypted, "decrypted": decrypted,
        "key_bits": bits,
        "classical_factoring_ops": f"~2^{round(math.log2(classical_ops),1)}",
        "quantum_factoring_ops": f"~{bits}³ = {quantum_ops}",
        "quantum_threat": "HIGH" if bits < 2048 else "MEDIUM"
    }

@app.get("/api/aes-analysis")
def aes_analysis(key_bits: int = 128):
    search_space = 2 ** key_bits
    classical_ops = search_space / 2
    quantum_ops = math.sqrt(search_space)
    quantum_speedup = classical_ops / quantum_ops

    secure_threshold = key_bits >= 256
    return {
        "key_bits": key_bits,
        "search_space": f"2^{key_bits}",
        "classical_ops": f"2^{key_bits - 1}",
        "quantum_ops_grover": f"2^{key_bits // 2}",
        "quantum_speedup": f"2^{key_bits // 2}x",
        "post_quantum_secure": secure_threshold,
        "recommendation": "AES-256 recommended for post-quantum security" if key_bits < 256 else "Secure against Grover's algorithm"
    }

@app.get("/api/comparison")
def algorithm_comparison():
    sizes = [16, 64, 256, 1024, 4096]
    data = []
    for bits in sizes:
        classical = bits ** 2
        quantum_shor = bits ** 3
        data.append({
            "key_bits": bits,
            "classical_classical_crypto": classical,
            "quantum_shor_ops": quantum_shor,
            "classical_search": 2 ** (bits - 1),
            "quantum_grover_ops": 2 ** (bits // 2)
        })
    return {"comparison": data}
