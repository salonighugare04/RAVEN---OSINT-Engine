import subprocess
import logging
from typing import Tuple, Optional

class DockerExecutor:
    """Handles execution of commands in Docker containers"""
    
    def __init__(self, container_name: str, timeout: int = 60):
        self.container_name = container_name
        self. timeout = timeout
        self.logger = logging.getLogger(f"DockerExecutor. {container_name}")
    
    def execute(self, command: str) -> Tuple[str, str, int]:
        """
        Execute command in Docker container. 
        
        Args:
            command: Command to run (without 'docker exec')
        
        Returns:
            Tuple of (stdout, stderr, return_code)
        """
        full_command = f"docker exec {self.container_name} {command}"
        
        self.logger.debug(f"Executing: {full_command}")
        
        try:
            result = subprocess.run(
                full_command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                encoding='utf-8',
                errors='replace'
            )
            
            stdout = result.stdout. strip() if result.stdout else ""
            stderr = result. stderr.strip() if result.stderr else ""
            return_code = result.returncode
            
                    # ADD THIS TOO
            print(f" Return code: {return_code}")
            print(f" Stdout length: {len(stdout)}")
            print(f" Stderr length: {len(stderr)}")
            if return_code != 0:
                self.logger.warning(f"Command failed with code {return_code}: {stderr}")
            
            return stdout, stderr, return_code
        
        except subprocess.TimeoutExpired:
            self.logger. error(f"Command timed out after {self.timeout}s")
            raise TimeoutError(f"Docker command timed out: {command}")
        
        except UnicodeDecodeError as e:
            self.logger.error(f"Unicode decode error: {e}")

            try: 
                result = subprocess.run(
                    full_command,
                    shell=True,
                    capture_output=True,
                    timeout=self.timeout
                )
                stdout = result.stdout.decode('utf-8', errors='replace').strip() if result.stdout else ""
                stderr = result.stderr.decode('utf-8', errors='replace').strip() if result.stderr else ""
                return stdout, stderr, result.returncode
            except Exception as retry_error:
                raise RuntimeError(f"Failed to decode Docker output: {e}") 

        except Exception as e:
            self. logger.error(f"Docker execution failed: {e}")
            raise RuntimeError(f"Failed to execute Docker command: {e}")
    
    def execute_with_output_file(self, command: str, output_path: str) -> str:
        """
        Execute command and return path to output file on host.
        
        Args:
            command: Command that writes to a file in /app/outputs
            output_path: Path inside container (e.g., /app/outputs/result.json)
        
        Returns: 
            Path to file on host filesystem
        """
        stdout, stderr, return_code = self.execute(command)
        
        if return_code != 0:
            raise RuntimeError(f"Command failed: {stderr}")
        
        # Convert container path to host path
        # Assumes volume mapping: ./data/outputs:/app/outputs
        host_path = output_path.replace('/app/outputs', 'data/outputs')
        
        return host_path
    
    def read_file(self, container_path: str) -> str:
        """Read a file from inside the container"""
        command = f"cat {container_path}"
        stdout, stderr, return_code = self.execute(command)
        
        if return_code != 0:
            raise FileNotFoundError(f"Could not read file: {container_path}")
        
        return stdout
    
    def file_exists(self, container_path: str) -> bool:
        """Check if a file exists in the container"""
        command = f"test -f {container_path} && echo 'exists'"
        stdout, _, _ = self.execute(command)
        return stdout == 'exists'