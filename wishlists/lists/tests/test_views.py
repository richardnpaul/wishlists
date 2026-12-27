# Django Imports
from django.contrib.auth.models import User
from django.test import TestCase

# Local
from ..forms import WishListForm
from ..models import Group, Item, Wishlist


class HomePageTest(TestCase):
    def test_uses_home_template(self):
        response = self.client.get("/")
        self.assertTemplateUsed(response, "home.html")

    def test_home_page_uses_wishlist_form(self):
        response = self.client.get("/")
        self.assertIsInstance(response.context["wishlist_form"], WishListForm)

    def test_home_page_shows_only_owned_wishlists(self):
        user = User.objects.create_user(username="homeuser", password="password")
        other_user = User.objects.create_user(username="otheruser", password="password")
        owned = Wishlist.objects.create(owner=user, title="My wishlist")
        shared = Wishlist.objects.create(owner=other_user, title="Shared wishlist")
        group = Group.objects.create(creator=other_user, name="Shared group")
        group.members.add(user)
        shared.groups.add(group)
        self.client.force_login(user)

        response = self.client.get("/")

        self.assertContains(response, owned.title)
        self.assertNotContains(response, shared.title)
        self.assertEqual(list(response.context["wishlists"]), [owned])

    def test_home_page_hides_archived_wishlists(self):
        user = User.objects.create_user(username="homeuser", password="password")
        active = Wishlist.objects.create(owner=user, title="Active wishlist")
        archived = Wishlist.objects.create(owner=user, title="Archived wishlist", archived=True)
        self.client.force_login(user)

        response = self.client.get("/")

        self.assertContains(response, active.title)
        self.assertNotContains(response, archived.title)
        self.assertEqual(list(response.context["wishlists"]), [active])


class NewListTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="newlistuser", password="password")
        self.client.force_login(self.user)

    def test_new_list_page_hides_archived_wishlists(self):
        active = Wishlist.objects.create(owner=self.user, title="Active wishlist")
        archived = Wishlist.objects.create(owner=self.user, title="Archived wishlist", archived=True)

        response = self.client.get("/wishlists/new/")

        self.assertContains(response, str(active.uuid))
        self.assertNotContains(response, str(archived.uuid))

    def test_can_save_post_request(self):
        self.client.post("/wishlists/new/", data={"title": "List no.1"})
        self.assertEqual(Wishlist.objects.count(), 1)
        new_wishlist = Wishlist.objects.first()
        self.assertEqual(new_wishlist.title, "List no.1")
        self.assertEqual(new_wishlist.owner, self.user)

    def test_redirects_after_post(self):
        response = self.client.post("/wishlists/new/", data={"title": "List no.1"})
        new_wishlist = Wishlist.objects.first()
        self.assertRedirects(response, f"/wishlists/{new_wishlist.uuid}/edit/")

    def test_title_with_surrounding_whitespace_redirects_to_new_list(self):
        response = self.client.post("/wishlists/new/", data={"title": "  Christmas  "})
        new_wishlist = Wishlist.objects.get()
        self.assertEqual(new_wishlist.title, "Christmas")
        self.assertRedirects(response, f"/wishlists/{new_wishlist.uuid}/edit/")

    def test_duplicate_title_shows_error_instead_of_500(self):
        self.client.post("/wishlists/new/", data={"title": "Christmas 2026 🎅"})
        response = self.client.post("/wishlists/new/", data={"title": "Christmas 2026 🎅"})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "new_list.html")
        self.assertContains(response, "You already have a wishlist with this title")
        self.assertEqual(Wishlist.objects.count(), 1)

    def test_same_title_allowed_for_different_owners(self):
        other = User.objects.create_user(username="other@example.com", email="other@example.com", password="pw")
        Wishlist.objects.create(owner=other, title="Christmas")
        response = self.client.post("/wishlists/new/", data={"title": "Christmas"})
        self.assertEqual(Wishlist.objects.filter(title="Christmas").count(), 2)
        self.assertEqual(response.status_code, 302)

    def test_for_invalid_input_renders_new_list_template(self):
        response = self.client.post("/wishlists/new/", data={"title": ""})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "new_list.html")

    def test_for_invalid_input_passes_form_to_template(self):
        response = self.client.post("/wishlists/new/", data={"title": ""})
        self.assertIsInstance(response.context["wishlist_form"], WishListForm)

    def test_invalid_list_items_arent_saved(self):
        self.client.post("/wishlists/new/", data={"title": ""})
        self.assertEqual(Wishlist.objects.count(), 0)
        self.assertEqual(Item.objects.count(), 0)

    def test_unauthenticated_user_redirected(self):
        self.client.logout()
        response = self.client.post("/wishlists/new/", data={"title": "List no.1"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)


class ListViewTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="listviewuser", password="password")
        self.other_user = User.objects.create_user(username="otheruser", password="password")
        self.client.force_login(self.user)

    def test_displays_only_items_for_that_list(self):
        correct_wishlist = Wishlist.objects.create(owner=self.user, title="Correct List")
        Item.objects.create(text="Christmas wish no.1", wishlist=correct_wishlist)
        Item.objects.create(text="Christmas wish no.2", wishlist=correct_wishlist)

        other_wishlist = Wishlist.objects.create(owner=self.other_user, title="Other List")
        Item.objects.create(text="Other Christmas wishlist item no.1", wishlist=other_wishlist)
        Item.objects.create(text="Other Christmas wishlist item no.2", wishlist=other_wishlist)

        response = self.client.get(f"/wishlists/{correct_wishlist.uuid}/")

        self.assertContains(response, "Christmas wish no.1")
        self.assertContains(response, "Christmas wish no.2")
        self.assertNotContains(response, "Other Christmas wishlist item no.1")
        self.assertNotContains(response, "Other Christmas wishlist item no.2")

    def test_uses_wishlist_template(self):
        wishlist = Wishlist.objects.create(owner=self.user, title="My List")
        response = self.client.get(f"/wishlists/{wishlist.uuid}/")
        self.assertTemplateUsed(response, "wishlist.html")

    def test_passes_correct_wishlist_to_template(self):
        Wishlist.objects.create(owner=self.user, title="List 1")
        correct_wishlist = Wishlist.objects.create(owner=self.user, title="List 2")
        response = self.client.get(f"/wishlists/{correct_wishlist.uuid}/")
        self.assertEqual(response.context["wishlist"], correct_wishlist)

    def test_can_save_a_post_request_to_create_list_item(self):
        self.client.force_login(self.user)
        correct_wishlist = Wishlist.objects.create(owner=self.user, title="Wishlist")
        self.client.post(
            f"/wishlists/{correct_wishlist.uuid}/item/create/",
            data={"text": "New item for existing wishlist"},
        )

        self.assertEqual(Item.objects.count(), 1)
        new_item = Item.objects.first()
        self.assertEqual(new_item.text, "New item for existing wishlist")
        self.assertEqual(new_item.wishlist, correct_wishlist)


class ItemNotesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="owner", first_name="Alex")
        cls.viewer = User.objects.create_user(username="viewer")
        cls.wishlist = Wishlist.objects.create(owner=cls.owner, title="Winter", is_private=False)
        cls.item = Item.objects.create(
            wishlist=cls.wishlist, text="Scarf", url="https://example.com/scarf", notes="Green & blue\n<size M>"
        )
        Item.objects.create(wishlist=cls.wishlist, text="Mug", notes="")

    def test_only_items_with_notes_have_a_disclosure(self):
        for user in (None, self.owner, self.viewer):
            with self.subTest(user=user):
                if user:
                    self.client.force_login(user)
                response = self.client.get(self.wishlist.get_absolute_url())
                self.assertContains(response, "<details", count=1)
                self.assertContains(response, "<summary", count=1)
                self.assertContains(response, "Notes")
                self.assertContains(response, "Green &amp; blue<br>&lt;size M&gt;")
                self.assertContains(response, '<a href="https://example.com/scarf">Scarf</a>', html=True)

    def test_notes_are_available_on_item_and_edit_pages(self):
        self.client.force_login(self.owner)
        for url in (
            self.item.get_absolute_url(),
            f"/wishlists/item/{self.item.uuid}/edit/",
            f"/wishlists/{self.wishlist.uuid}/edit/",
        ):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), "<summary", count=1)

    def test_purchases_keep_the_recipient_and_notes(self):
        self.item.gifter = self.viewer
        self.item.save()
        self.client.force_login(self.viewer)
        for url in ("/wishlists/items/", "/wishlists/items/return/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, "Scarf (Alex)")
                self.assertContains(response, "<summary", count=1)


class AuthorizationTest(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="password")
        self.attacker = User.objects.create_user(username="attacker", password="password")
        self.wishlist = Wishlist.objects.create(owner=self.owner, title="Owner's Wishlist")
        self.item = Item.objects.create(text="Owner Item", wishlist=self.wishlist)

    def test_user_cannot_create_item_on_others_wishlist(self):
        self.client.force_login(self.attacker)
        response = self.client.post(
            f"/wishlists/{self.wishlist.uuid}/item/create/",
            data={"text": "Malicious Item"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Item.objects.filter(text="Malicious Item").count(), 0)

    def test_user_cannot_edit_others_wishlist(self):
        self.client.force_login(self.attacker)
        response = self.client.get(f"/wishlists/{self.wishlist.uuid}/edit/")
        self.assertEqual(response.status_code, 403)

    def test_user_cannot_edit_others_item(self):
        self.client.force_login(self.attacker)
        response = self.client.get(f"/wishlists/item/{self.item.uuid}/edit/")
        self.assertEqual(response.status_code, 403)
        response = self.client.post(
            f"/wishlists/item/{self.item.uuid}/edit/",
            data={"text": "Hacked Item"},
        )
        self.assertEqual(response.status_code, 403)
        self.item.refresh_from_db()
        self.assertEqual(self.item.text, "Owner Item")

    def test_user_cannot_save_others_item(self):
        self.client.force_login(self.attacker)
        response = self.client.post(
            f"/wishlists/item/{self.item.uuid}/save/",
            data={"text": "Hacked Item"},
        )
        self.assertEqual(response.status_code, 403)
        self.item.refresh_from_db()
        self.assertEqual(self.item.text, "Owner Item")

    def test_user_cannot_archive_others_wishlist(self):
        self.client.force_login(self.attacker)
        response = self.client.post(f"/wishlists/{self.wishlist.uuid}/archive/")
        self.assertEqual(response.status_code, 403)
        self.wishlist.refresh_from_db()
        self.assertFalse(self.wishlist.archived)

    def test_owner_can_edit_own_item(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            f"/wishlists/item/{self.item.uuid}/edit/",
            data={"text": "Updated Item", "priority": "2"},
        )
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.text, "Updated Item")
        self.assertEqual(self.item.priority, "2")


class EditItemPageTest(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="password")
        self.wishlist = Wishlist.objects.create(owner=self.owner, title="Owner's Wishlist")
        self.item = Item.objects.create(
            text="Owner Item",
            url="https://example.com/",
            price="9.99",
            priority="2",
            notes="Blue",
            wishlist=self.wishlist,
        )
        self.edit_url = f"/wishlists/item/{self.item.uuid}/edit/"
        self.client.force_login(self.owner)

    def test_item_page_links_to_edit_page(self):
        response = self.client.get(f"/wishlists/item/{self.item.uuid}/")
        self.assertContains(response, f'<a href="{self.edit_url}"')
        self.assertNotContains(response, f'<form method="POST" action="{self.edit_url}"')

    def test_edit_page_is_prefilled_with_item(self):
        response = self.client.get(self.edit_url)
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFalse(form.is_bound)
        self.assertContains(response, 'value="Owner Item"')
        self.assertContains(response, 'value="https://example.com/"')
        self.assertContains(response, 'value="9.99"')
        self.assertContains(response, "Blue</textarea>")
        self.assertContains(response, '<option value="2" selected>')

    def test_edit_form_submits_to_edit_page(self):
        response = self.client.get(self.edit_url)
        self.assertContains(response, f'<form method="POST" action="{self.edit_url}">')

    def test_invalid_edit_shows_errors_and_keeps_item(self):
        response = self.client.post(self.edit_url, data={"text": "", "priority": "2"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You can&#x27;t have an empty wishlist item")
        self.item.refresh_from_db()
        self.assertEqual(self.item.text, "Owner Item")
