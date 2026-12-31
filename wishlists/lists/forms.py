# Django Imports
from django import forms

# Local
from .models import CURRENCY_CHOICES, Group, Item, Wishlist


EMPTY_ITEM_ERROR = "You can't have an empty wishlist item"
DUPLICATE_WISHLIST_ERROR = "You already have a wishlist with this title"


class WishListForm(forms.ModelForm):
    class Meta:
        model = Wishlist
        fields = ("title",)
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "Enter a title for your wishlist here",
                    "class": "form-control input-lg",
                }
            )
        }
        error_messages = {"title": {"required": "You can't have an empty wishlist title"}}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_title(self):
        # "owner" isn't a form field, so ModelForm skips the (owner, title)
        # unique_together check and a duplicate would hit the DB constraint.
        title = self.cleaned_data["title"]
        if self.owner is not None and Wishlist.objects.filter(owner=self.owner, title=title).exists():
            raise forms.ValidationError(DUPLICATE_WISHLIST_ERROR)
        return title

    def save(self, as_user):
        self.instance.owner = as_user
        if "is_private" in self.data:
            val = self.data.get("is_private")
            self.instance.is_private = val in (True, "true", "True", "on", "1", 1)
        else:
            self.instance.is_private = True
        return super().save()


class GroupForm(forms.ModelForm):
    name = forms.CharField(
        max_length=128,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Enter a group name here",
                "class": "form-control input-lg",
            }
        ),
        error_messages={"required": "Group name is required"},
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "placeholder": "Enter group description (optional)",
                "class": "form-control",
                "rows": 3,
            }
        ),
    )

    class Meta:
        model = Group
        fields = ("name", "description")


class WishlistPrivacyForm(forms.ModelForm):
    is_private = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "custom-control-input", "id": "id_is_private"}),
        label="Private wishlist",
        help_text=(
            "When on, only you and members of the groups you pick below can see this list. "
            "Turn it off to make the list public: anyone with the link can view it, even without signing in."
        ),
    )
    groups = forms.ModelMultipleChoiceField(
        queryset=Group.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
        label="Share with groups",
        help_text="Members of the selected groups can view this list. Only groups you belong to are shown.",
    )

    class Meta:
        model = Wishlist
        fields = ("is_private", "groups")

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Only offer groups the owner belongs to; anything else posted is rejected as an invalid choice.
        owner = user or self.instance.owner
        self.fields["groups"].queryset = owner.subscribed_groups.order_by("name")


class ItemForm(forms.ModelForm):
    url = forms.URLField(
        max_length=500,
        required=False,
        widget=forms.URLInput(
            attrs={
                "placeholder": "Enter a the website address to a wishlist item here",
                "class": "form-control",
            }
        ),
    )
    price = forms.DecimalField(
        required=False,
        max_digits=16,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
        error_messages={
            "invalid": "Enter a number without a currency symbol, e.g. 9.99. Choose the currency below instead."
        },
    )
    currency = forms.ChoiceField(
        choices=CURRENCY_CHOICES,
        required=False,
        initial="",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    priority = forms.ChoiceField(
        choices=Item.PRIORITY_CHOICES,
        initial="3",
        required=False,
        widget=forms.Select(attrs={"class": "form-check-input"}),
    )
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": "form-control"}))

    class Meta:
        model = Item
        fields = ("text", "url", "price", "currency", "priority", "notes")
        widgets = {
            "text": forms.TextInput(
                attrs={
                    "placeholder": "Enter a wishlist item here",
                    "class": "form-control",
                }
            ),
        }
        error_messages = {
            "text": {"required": EMPTY_ITEM_ERROR},
        }

    def clean_priority(self):
        return self.cleaned_data.get("priority") or "3"

    def save(self, for_list, as_user):
        self.instance.wishlist = for_list
        if not self.instance.wishlist.owner == as_user:
            raise forms.ValidationError
        return super(ItemForm, self).save()


class ArchiveItemForm(forms.ModelForm):
    archived = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-control-sm form-check-input m-0"}),
    )

    class Meta:
        model = Item
        fields = ("text", "archived")
        exclude = [
            "url",
            "price",
            "priority",
            "notes",
            "created",
            "modified",
            "uuid",
            "wishlist",
            "ordered",
            "delivered",
            "wrapped",
        ]
        widgets = {
            "text": forms.TextInput(attrs={"readonly": "readonly"}),
            "archived": forms.CheckboxInput(),
        }

    def save(self, as_user):
        self.instance.item = self.cleaned_data["id"]
        if not self.instance.item.gifter == as_user:
            raise forms.ValidationError
        return super(ArchiveItemForm, self).save()


class BoughtItemForm(forms.ModelForm):
    text = forms.CharField(required=False)
    url = forms.URLField(required=False)
    notes = forms.CharField(required=False)

    ordered = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-control-sm form-check-input m-0"}),
    )
    delivered = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-control-sm form-check-input m-0"}),
    )
    wrapped = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-control-sm form-check-input m-0"}),
    )

    class Meta:
        model = Item
        fields = ["text", "url", "notes", "ordered", "delivered", "wrapped"]
        exclude = [
            "price",
            "priority",
            "created",
            "modified",
            "uuid",
            "wishlist",
            "archived",
        ]
        widgets = {
            "text": forms.TextInput(attrs={"readonly": "readonly"}),
            "url": forms.Textarea(attrs={"readonly": "readonly"}),
            "notes": forms.Textarea(attrs={"readonly": "readonly"}),
            "ordered": forms.CheckboxInput(),
            "delivered": forms.CheckboxInput(),
            "wrapped": forms.CheckboxInput(),
        }

    def save(self, as_user):
        self.instance.item = self.cleaned_data["id"]
        if not self.instance.item.gifter == as_user:
            raise forms.ValidationError
        return super(BoughtItemForm, self).save()
