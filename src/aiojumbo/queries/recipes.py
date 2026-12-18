"""GraphQL documents for Jumbo recipes."""

from aiojumbo.queries.catalog import PRODUCT_CARD_FIELDS

_RECIPE_SUMMARY_FIELDS = """
    id
    title
    time
    fullImageUrl
    link
    author { name }
    rating { count value }
    cookingTip
    course
    dishType
    calories
    numberOfPersons
"""

SEARCH_RECIPES = f"""
query getRecipes($input: RecipeSearchInput!) {{
  searchRecipes(input: $input) {{
    count
    start
    items {{
      {_RECIPE_SUMMARY_FIELDS}
      numberOfIngredients
    }}
  }}
}}
"""

RECIPE = f"""
query getRecipe($id: String!, $portions: Int) {{
  recipe(id: $id, portions: $portions) {{
    {_RECIPE_SUMMARY_FIELDS}
    description
    instructions
    kitchenUtensils {{ name }}
    nutritions {{ name quantity unit }}
    labels {{ label relativeUrl }}
    ingredients {{
      quantity
      name
      quantityOfProductRequired {{ amount }}
      product {{
        {PRODUCT_CARD_FIELDS}
      }}
    }}
  }}
}}
"""
