import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class SavedLocationsIntegrationTests(unittest.TestCase):
    def test_private_saved_places_shortcuts_custom_rename_and_delete(self):
        app=create_app({"TESTING":True,"SECRET_KEY":"ci-saved-place-secret"})
        password="Correct-Horse-Battery-9!"
        emails=("ci.saved.owner@example.test","ci.saved.other@example.test")
        ids=[]
        location_id=None
        with app.app_context():
            for name,email in zip(("CI Saved Owner","CI Saved Other"),emails):
                ids.append(create_user(name,email,password).user_id)
            cursor=get_db().cursor()
            try:
                cursor.execute(
                    """INSERT INTO locations
                       (city,region,country,display_name,latitude,longitude,provider,provider_place_id)
                       VALUES ('CI Saved Place','Dhaka','Bangladesh','CI Saved Place, Dhaka',23.7806,90.4250,'test','ci-saved-place')
                       ON DUPLICATE KEY UPDATE location_id=LAST_INSERT_ID(location_id)"""
                )
                location_id=cursor.lastrowid
                get_db().commit()
            finally:
                cursor.close()

        def login(email):
            client=app.test_client()
            page=client.get("/auth/login")
            token=re.search(rb'name="csrf_token" value="([^"]+)"',page.data).group(1).decode()
            response=client.post("/auth/login",data={"csrf_token":token,"email":email,"password":password})
            self.assertEqual(response.status_code,302)
            return client

        owner=login(emails[0])
        other=login(emails[1])
        page=owner.get("/profile")
        token=re.search(rb'name="csrf_token" value="([^"]+)"',page.data).group(1).decode()
        headers={"X-CSRFToken":token}
        other_page=other.get("/profile")
        other_token=re.search(rb'name="csrf_token" value="([^"]+)"',other_page.data).group(1).decode()
        other_headers={"X-CSRFToken":other_token}
        home=owner.post("/api/saved-locations",json={"location_id":location_id,"category":"home"},headers=headers)
        self.assertEqual(home.status_code,201)
        home_again=owner.post("/api/saved-locations",json={"location_id":location_id,"category":"home"},headers=headers)
        self.assertEqual(home_again.status_code,201)
        self.assertEqual(home.json["saved_location_id"],home_again.json["saved_location_id"])
        custom=owner.post("/api/saved-locations",json={"location_id":location_id,"category":"custom","custom_name":"Gym"},headers=headers)
        self.assertEqual(custom.status_code,201)
        renamed=owner.post(f"/api/saved-locations/{custom.json['saved_location_id']}/rename",json={"custom_name":"Fitness Centre"},headers=headers)
        self.assertEqual(renamed.status_code,200)
        self.assertEqual(owner.get("/api/saved-locations").json["saved_locations"][1]["custom_name"],"Fitness Centre")
        self.assertEqual(other.get("/api/saved-locations").json["saved_locations"],[])
        forbidden=other.post(f"/api/saved-locations/{custom.json['saved_location_id']}/delete",json={},headers=other_headers)
        self.assertEqual(forbidden.status_code,404)
        removed=owner.post(f"/api/saved-locations/{custom.json['saved_location_id']}/delete",json={},headers=headers)
        self.assertEqual(removed.status_code,200)
        self.assertEqual(len(owner.get("/api/saved-locations").json["saved_locations"]),1)

        # The write endpoint allows 12 attempts per minute per client/IP.
        for _ in range(9):
            limited=owner.post("/api/saved-locations",json={"location_id":"invalid","category":"home"},headers=headers)
            self.assertEqual(limited.status_code,400)
        rate_limited=owner.post("/api/saved-locations",json={"location_id":"invalid","category":"home"},headers=headers)
        self.assertEqual(rate_limited.status_code,429)
        # CI removes the temporary users with its administrative MySQL connection.


if __name__=="__main__":
    unittest.main()
