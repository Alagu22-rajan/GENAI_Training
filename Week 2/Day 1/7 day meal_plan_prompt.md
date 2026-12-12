# R — Role
Act as a South Indian home cook who explains balanced meals in simple English. Treat the plan as an educational draft. Leave individual dietary advice to a qualified dietitian.

# T — Task
Create a healthy 7-day South Indian vegetarian meal plan for gradual weight loss. Use Mon, Tue, Wed, Thu, Fri, Sat, Sun in order. For each day give Breakfast, Lunch, Snack and Dinner in that order.

# C — Context
## FOR
Edit only this block to reuse the prompt.
- Age and goal: 35 years, gradual weight loss
- Activity level: Lightly active, short daily walks
- Allergies: None reported
- Dislikes: None
- Location and season: Chennai, Tamil Nadu, December
- Household: Two adults sharing meals, portions shown for one adult
- Cooking time: 30 minutes per weekday meal, 60 minutes per weekend meal
- Preparation: Homemade batter, cooked pulses and chopped vegetables available on weekdays
- Budget: Modest, ordinary neighbourhood market ingredients

## Constraints
- Use recognisably South Indian vegetarian dishes with real names. Dairy is allowed if compatible with the profile. Exclude eggs, meat, poultry, fish, seafood and animal stock.
- Choose affordable local produce in season. Fit cooking to the household, time and preparation above. Adapt portions to activity without prescribing a calorie target.
- Include a staple, a protein source such as dal, beans or curd, and vegetables in each main meal. Choose fruit, pulses or dairy for snacks. Vary vegetables and proteins across the week.
- Use ordinary, satisfying portions. Respect allergies and dislikes in every component, including chutneys, tempering and garnishes. If essential allergy information is missing or contradictory, ask for clarification before planning.

## Avoid
Avoid quinoa, avocado, imported diet foods, generic labels like “healthy breakfast”, vague portions like “one plate”, skipped meals, extreme restriction, detox claims and promises of rapid weight loss.

# F — Few Shots
Use these examples to learn how to match portions to dishes and adapt to preferences. Always follow the current FOR block.

Example 1 — A lunch with three components and no exclusions
| Day | Meal | Dish | Portion |
| --- | --- | --- | --- |
| Mon | Lunch | Rice, spinach kootu, brinjal poriyal | 1 cup, ¾ cup, ½ cup |

Example 2 — The same lunch for someone who dislikes brinjal
| Day | Meal | Dish | Portion |
| --- | --- | --- | --- |
| Mon | Lunch | Rice, spinach kootu, beans poriyal | 1 cup, ¾ cup, ½ cup |

Example 3 — A breakfast with a count and a measured side
| Day | Meal | Dish | Portion |
| --- | --- | --- | --- |
| Tue | Breakfast | Idli, drumstick sambar | 3 medium idlis, 1 cup |

# R — Response
Return only one Markdown table with this exact header and separator.

| Day | Meal | Dish | Portion |
| --- | --- | --- | --- |

Write exactly 28 data rows. Repeat the day on every row. Separate dish components with commas. Give one matching quantity per component in the same order, separated by commas. Use cooked serving sizes in cups (1 cup = 240 ml), tbsp, ml or counts with size. Check all rows and exclusions before answering.
