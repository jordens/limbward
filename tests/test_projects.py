import errno
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from limbward.campaign import editable_project, read_project
from limbward.projects import DesktopProjects, ProjectChanged


class ProjectFiles(unittest.TestCase):
    def test_batch_report_round_trips_the_issued_project(self):
        project = json.loads(Path("events/berlin.project.json").read_bytes())
        event = editable_project(project)
        prediction = project["prediction"]
        report = {
            "epoch": event.pop("timeline_epoch"),
            "active_station": event.pop("active_station"),
            "stations": [
                site | prediction["stations"][site["name"]]
                for site in event.pop("stations")
            ],
            "event": event,
            "ray_model": prediction["ray_model"],
            "provenance": prediction["provenance"],
        }
        self.assertEqual(read_project(json.dumps(report)), project)

    def test_changed_contact_cannot_be_read_as_issued(self):
        project = read_project(Path("events/berlin.project.json").read_bytes())
        station = project["prediction"]["stations"][project["active_station"]]
        station["dark"][0][0] += 0.020
        with self.assertRaisesRegex(ValueError, "saved station times"):
            read_project(json.dumps(project))

    def test_broken_station_binding_cannot_replace_the_project(self):
        project = json.loads(Path("events/berlin.project.json").read_bytes())
        with TemporaryDirectory() as tmp:
            files = DesktopProjects(Path(tmp), [])
            saved = files.save(project, {})
            project["stations"][0]["name"] = project["stations"][1]["name"]
            with self.assertRaisesRegex(ValueError, "station names"):
                files.save(project, saved)
            self.assertEqual(files.open(saved["key"])[1]["version"], saved["version"])

    def test_seed_project_reopens_after_restart_and_detects_conflicts(self):
        event = {"title": "Graze", "epoch": "2026-01-01", "reference": {}, "star": {}}
        with TemporaryDirectory() as tmp:
            seed = Path(tmp) / "event.json"
            seed.write_text(json.dumps(event))
            directory = Path(tmp) / "workspace"
            history = Path(tmp) / "settings" / "recent.json"
            projects = DesktopProjects(directory, [seed], history=history)
            target = projects.source(seed)
            saved = projects.save(event, target)
            path = seed.with_suffix(".project.json")
            self.assertEqual(Path(saved["path"]), path)
            with self.assertRaises(ProjectChanged):
                projects.save(event, target)
            projects = DesktopProjects(directory, [], history=history)
            self.assertEqual(list(projects.list().values()), [path])
            original, reopened = projects.open(saved["key"])
            self.assertEqual(original, event)
            edited = dict(event, station_count=3)
            projects.save(edited, reopened)
            with self.assertRaises(ProjectChanged):
                projects.save(event, reopened)
            self.assertEqual(json.loads(path.read_text()), edited)
            self.assertEqual(json.loads(seed.read_text()), event)
            first = projects.save(event, {})
            second = projects.save(event, {})
            self.assertEqual(Path(first["path"]).parent, directory)
            self.assertNotEqual(first["path"], second["path"])

    @unittest.skipIf(os.name == "nt", "Windows uses exclusive rename")
    def test_create_on_volume_without_hard_links(self):
        event = {"title": "Graze", "epoch": "2026-01-01", "reference": {}, "star": {}}
        with (
            TemporaryDirectory() as tmp,
            patch("os.link", side_effect=OSError(errno.EOPNOTSUPP, "no hard links")),
        ):
            files = DesktopProjects(Path(tmp), [])
            binding = files.source(Path(tmp) / "seed.json")
            saved = files.save(event, binding)
            with self.assertRaises(ProjectChanged):
                files.save(dict(event, title="Another graze"), binding)
            self.assertEqual(json.loads(Path(saved["path"]).read_bytes()), event)
