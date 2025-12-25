#!/usr/bin/env python3
"""
Docker Test Environment Management Script

This script provides utilities for managing the PostgreSQL Docker test environment.
It can start, stop, and check the status of test database containers.
"""

import os
import sys
import time
import subprocess
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DockerTestEnvironment:
    """Manage PostgreSQL Docker test environment."""
    
    def __init__(self, compose_file="docker-compose.test.yml"):
        self.compose_file = compose_file
        self.project_dir = Path(__file__).parent.parent
        self.docker_dir = self.project_dir / "docker"
        
    def run_docker_compose(self, command, service=None):
        """Run docker compose command."""
        cmd = ["docker", "compose", "-f", str(self.docker_dir / self.compose_file)]
        
        if service:
            cmd.extend([service])
            
        cmd.extend(command.split())
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout
        except subprocess.CalledProcessError as e:
            logger.error(f"Docker compose command failed: {e}")
            logger.error(f"Stderr: {e.stderr}")
            return None
    
    def start_environment(self, service=None):
        """Start the test environment."""
        logger.info("Starting PostgreSQL test environment...")
        result = self.run_docker_compose("up -d", service)
        if result:
            logger.info("Test environment started successfully")
            self.wait_for_services()
        return result
    
    def stop_environment(self, service=None):
        """Stop the test environment."""
        logger.info("Stopping PostgreSQL test environment...")
        result = self.run_docker_compose("down", service)
        if result:
            logger.info("Test environment stopped successfully")
        return result
    
    def restart_environment(self, service=None):
        """Restart the test environment."""
        logger.info("Restarting PostgreSQL test environment...")
        self.stop_environment(service)
        time.sleep(2)
        return self.start_environment(service)
    
    def check_status(self):
        """Check the status of test environment."""
        logger.info("Checking test environment status...")
        result = self.run_docker_compose("ps")
        if result:
            logger.info("Current container status:")
            print(result)
        return result
    
    def logs(self, service=None, follow=False):
        """Show logs from the test environment."""
        cmd = "logs"
        if follow:
            cmd += " -f"
            
        result = self.run_docker_compose(cmd, service)
        if result:
            print(result)
        return result
    
    def wait_for_services(self, timeout=60):
        """Wait for services to be healthy."""
        logger.info("Waiting for services to be ready...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status_output = self.run_docker_compose("ps --format json")
            if status_output:
                # Check if all services are healthy
                import json
                try:
                    services = json.loads(status_output)
                    all_healthy = all(
                        service.get('State', '').lower() == 'running'
                        for service in services
                    )
                    if all_healthy:
                        logger.info("All services are healthy and ready")
                        return True
                except json.JSONDecodeError:
                    pass
            
            time.sleep(5)
            logger.info("Waiting for services to be ready...")
        
        logger.error("Timeout waiting for services to be ready")
        return False
    
    def cleanup(self):
        """Clean up the test environment (remove containers and volumes)."""
        logger.info("Cleaning up test environment...")
        result = self.run_docker_compose("down -v")
        if result:
            logger.info("Test environment cleaned up successfully")
        return result


def main():
    """Main function for command-line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Manage PostgreSQL Docker test environment")
    parser.add_argument("action", choices=["start", "stop", "restart", "status", "logs", "cleanup"],
                       help="Action to perform")
    parser.add_argument("--service", help="Specific service to manage")
    parser.add_argument("--follow", action="store_true", help="Follow logs (for logs action)")
    
    args = parser.parse_args()
    
    env = DockerTestEnvironment()
    
    if args.action == "start":
        env.start_environment(args.service)
    elif args.action == "stop":
        env.stop_environment(args.service)
    elif args.action == "restart":
        env.restart_environment(args.service)
    elif args.action == "status":
        env.check_status()
    elif args.action == "logs":
        env.logs(args.service, args.follow)
    elif args.action == "cleanup":
        env.cleanup()


if __name__ == "__main__":
    main()