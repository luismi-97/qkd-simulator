from qiskit_aer import AerSimulator
 
 
def make_backend(method: str = "density_matrix") -> AerSimulator:
    return AerSimulator(
        method=method,
        max_parallel_threads=1,
        max_parallel_experiments=1,
        max_parallel_shots=1,
    )
 