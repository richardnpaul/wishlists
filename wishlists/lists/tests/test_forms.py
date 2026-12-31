# Standard Library Imports
from decimal import Decimal

# Django Imports
from django.contrib.auth.models import User
from django.test import TestCase

# Local
from ..forms import EMPTY_ITEM_ERROR, ItemForm, WishListForm
from ..models import Item, Wishlist


class ItemFormTest(TestCase):
    def test_form_renders_item_input_text(self):
        form = ItemForm()
        self.assertIn('placeholder="Enter a wishlist item here"', form.as_p())
        self.assertIn('class="form-control"', form.as_p())

    def test_form_validation_for_blank_items(self):
        form = ItemForm(data={"text": ""})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["text"], [EMPTY_ITEM_ERROR])

    def test_form_save_handles_saving_to_a_list(self):
        user = User.objects.create_user(username="testuser", password="password")
        wishlist = Wishlist.objects.create(owner=user, title="Test Wishlist")
        form = ItemForm(data={"text": "do me"})
        self.assertTrue(form.is_valid())
        new_item = form.save(for_list=wishlist, as_user=user)
        self.assertEqual(new_item, Item.objects.first())
        self.assertEqual(new_item.text, "do me")
        self.assertEqual(new_item.wishlist, wishlist)

    def test_price_rejects_currency_symbols(self):
        form = ItemForm(data={"text": "do me", "price": "£9.99"})
        self.assertFalse(form.is_valid())
        self.assertIn("price", form.errors)

    def test_price_rejects_too_many_decimal_places(self):
        form = ItemForm(data={"text": "do me", "price": "9.999"})
        self.assertFalse(form.is_valid())
        self.assertIn("price", form.errors)

    def test_form_saves_currency_and_renders_price_with_symbol(self):
        user = User.objects.create_user(username="currencyuser", password="testpassword123")
        wishlist = Wishlist.objects.create(owner=user, title="Test Wishlist")
        form = ItemForm(data={"text": "do me", "price": "9.99", "currency": "GBP"})
        self.assertTrue(form.is_valid(), form.errors)
        item = form.save(for_list=wishlist, as_user=user)
        self.assertEqual(item.price, Decimal("9.99"))
        self.assertEqual(item.currency, "GBP")
        self.assertEqual(item.price_display, "£9.99")

    def test_price_display_without_currency(self):
        user = User.objects.create_user(username="currencyuser2", password="testpassword123")
        wishlist = Wishlist.objects.create(owner=user, title="Test Wishlist")
        form = ItemForm(data={"text": "do me", "price": "10"})
        self.assertTrue(form.is_valid(), form.errors)
        item = form.save(for_list=wishlist, as_user=user)
        self.assertEqual(item.price_display, "10")


class WishListFormTest(TestCase):
    def test_form_renders_title_input(self):
        form = WishListForm()
        self.assertIn('placeholder="Enter a title for your wishlist here"', form.as_p())

    def test_form_validation_for_blank_title(self):
        form = WishListForm(data={"title": ""})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["title"], ["You can't have an empty wishlist title"])

    def test_form_save(self):
        user = User.objects.create_user(username="testuser2", password="password")
        form = WishListForm(data={"title": "Birthday Wishes"})
        self.assertTrue(form.is_valid())
        wishlist = form.save(as_user=user)
        self.assertEqual(wishlist.title, "Birthday Wishes")
        self.assertEqual(wishlist.owner, user)
