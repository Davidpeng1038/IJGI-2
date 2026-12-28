"""Fit all outer and inner models (about one hour on two cores; finished tasks are cached in cache/)."""
from src import models
def main(): models.run()
if __name__ == "__main__": main()
