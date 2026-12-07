"""Lets you start the whole system with:  python3 patient_record_system"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
runpy.run_path(os.path.join(HERE, "run.py"), run_name="__main__")
