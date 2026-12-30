"""Build SkillPath's original introductory mathematics bank. Python 3 stdlib only."""
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parent
SKILLS = [
    ("arithmetic", "Number sense", "Work with counts, equal groups, and multi-step calculations.", [],
     "Start by naming what you are counting. Addition joins groups; subtraction finds a difference. Multiplication counts equal groups, and division splits a total or counts how many groups fit. In an expression, work inside parentheses first, then multiply or divide from left to right, then add or subtract from left to right. As a check, estimate before calculating: 39 × 3 should be near 120, not 12."),
    ("fractions", "Fractions", "Compare, combine, and scale parts of the same whole.", ["arithmetic"],
     "A denominator names how many equal parts make one whole. The numerator counts the parts. To add or compare fractions, rename them in matching pieces: 1/2 is 3/6, so 1/2 + 1/6 is 4/6. To find a fraction of an amount, divide by the denominator, then multiply by the numerator. The size of the original whole matters."),
    ("decimals", "Decimals", "Use place value to reason about money, measures, and precision.", ["fractions"],
     "The first place after the decimal point counts tenths, then hundredths, then thousandths. The numbers 0.6 and 0.60 are equal: six tenths are sixty hundredths. Align decimal points to add and subtract. To multiply, estimate the size first. To divide by a decimal, multiply both numbers by the same power of ten so the divisor becomes a whole number."),
    ("percentages", "Percentages", "Find a part, rate, or original amount in a proportional change.", ["decimals"],
     "A percent means a number out of 100. For example, 15% of 80 is 0.15 × 80. To find a percentage, divide the part by the whole first. When an amount changes, the starting amount is the whole: after a 30% decrease you keep 70% of the original. For two changes in a row, apply the second rate to the new amount."),
    ("algebra", "Algebra", "Represent a situation with an expression and solve for an unknown.", ["arithmetic"],
     "A variable stands for a number. Substitute a known value to evaluate an expression. An equation is a balance: add or subtract the same amount on both sides. You can also multiply or divide both sides by the same nonzero number. For example, 3x + 2 = 17 becomes 3x = 15, then x = 5. Substitute your answer in the original equation to check both sides match."),
    ("geometry", "Geometry", "Distinguish boundary, surface, and volume in everyday shapes.", ["arithmetic"],
     "Ask what the measurement covers. Perimeter follows the boundary and uses length units. Area counts unit squares; a rectangle has area length × width. A triangle is half of a rectangle with the same base and perpendicular height. Volume counts unit cubes: multiply length, width, and height for a rectangular box. Mark every dimension in the same unit first."),
]

# Each row is an independent question. The four pipe-separated answers list the
# correct value first in the source only; the shipped option order is mixed.
# All units are explicitly in the prompt so choices compare like with like.
BANK = {
"arithmetic": """
A library shelf holds 28 books. Another 17 fit beside them. How many books are on the shelf now?;45|35|46|11;Break 17 into a ten and seven ones.;28 + 10 = 38. Seven more makes 45 books.
A tram starts with 62 riders. At one stop 19 leave and nobody boards. How many stay on board?;43|53|81|41;Try subtracting 20, then adjust.;62 − 20 = 42. Since only 19 left, add one back: 43.
A rack holds 7 trays with 6 cups on each. How many cups does the rack hold?;42|13|36|48;Count equal groups rather than adding the two labels.;Seven groups of six gives 7 × 6 = 42 cups.
Thirty-six seedlings are shared equally among 4 beds. How many go in each bed?;9|8|32|12;Ask which number multiplied by four gives the total.;36 ÷ 4 = 9 seedlings per bed. Four groups of nine give 36.
At midnight the temperature is −3 degrees. By breakfast it has risen 8 degrees. What is the breakfast temperature in degrees?;5|-11|-5|11;Count up to zero before counting the rest of the rise.;Three degrees take −3 to zero. The remaining five take it to +5.
What is the value of 18 − 3 × 4?;6|60|12|15;Do the multiplication before the subtraction.;3 × 4 is 12. Subtract it from 18 to get 6.
A team has 53 flags. It ties them into complete bundles of 8. How many flags remain loose?;5|6|7|48;Find the largest multiple of eight that fits.;Six bundles use 6 × 8 = 48 flags. The remaining 53 − 48 = 5 are loose.
A market buys 5 boxes of 12 pears and sets aside 14 bruised pears. How many can it sell?;46|74|58|56;Count the full boxes before removing damaged fruit.;5 × 12 = 60 pears in total. Taking away 14 leaves 46.
A 95-minute recording starts at 14:40. At what time does it end, written as HH:MM?;16:15|15:35|16:35|15:15;Count up to the next hour, then use the remaining minutes.;Twenty minutes gets to 15:00. The remaining 75 minutes ends at 16:15.
Seventy-four pupils need seats. Each minibus seats 12 pupils. What is the fewest number of minibuses that can seat everyone?;7|6|8|12;Check whether a partial group needs its own vehicle.;Six buses fit 72 pupils. Two pupils still need seats, so a seventh bus is necessary.
A workshop needs 96 bolts. It already has 18 and buys 3 equal bags to reach exactly 96. How many bolts are in each bag?;26|32|38|78;Find the amount still missing before dividing.;96 − 18 = 78 more bolts are needed. Splitting 78 into three bags gives 26.
Four friends pay 9 units each for tickets. A single 8-unit group discount is applied and a single 3-unit fee is added. What is the final bill in units?;31|20|41|28;Apply the group changes once, not once per person.;Four tickets cost 4 × 9 = 36. The final bill is 36 − 8 + 3 = 31.
""",
"fractions": """
A tray is divided into 10 equal sections. Three sections hold herbs. What fraction of the tray holds herbs?;3/10|7/10|10/3|3/7;Name the total number of equal sections first.;The whole tray has ten equal sections, and three are occupied by herbs: 3/10.
Which fraction names the same amount as 2/3?;8/12|2/12|4/9|6/12;Scale the top and bottom by the same factor.;Multiplying both 2 and 3 by 4 gives 8/12 without changing the value.
A ribbon is 7/8 metre long. You cut off 3/8 metre. How many metres remain?;1/2|1/4|5/8|1;Count remaining eighths before simplifying.;7/8 − 3/8 = 4/8. Four of eight equal parts is one half.
Which of these fractions is greatest?;5/6|3/4|2/3|1/2;Rewrite all four using twelfths.;5/6 is 10/12, ahead of 3/4 (9/12), 2/3 (8/12), and 1/2 (6/12).
A jug holds 1/3 litre. You pour in another 1/4 litre. How many litres are in the jug?;7/12|2/7|1/2|5/12;Find a shared denominator for thirds and quarters.;1/3 is 4/12 and 1/4 is 3/12. Together they make 7/12 litre.
Two fifths of the 35 seats in a room are reserved. How many seats are reserved?;14|7|21|17;Find the number of seats in one fifth first.;35 ÷ 5 = 7 seats per fifth. Two fifths contain 2 × 7 = 14 seats.
A walk covers 1 and 3/4 kilometres before lunch and 1/2 kilometre after lunch. How many kilometres is that in total?;9/4|7/4|3/2|11/4;Express both distances in quarters.;The first distance is 7/4 km and the second is 2/4 km. Their sum is 9/4 km.
A recipe needs 3/4 cup of oats. You make only 2/3 of one recipe. How many cups of oats do you need?;1/2|5/7|9/8|2/7;A fraction of a fraction calls for multiplication.;Multiply 3/4 by 2/3 to get 6/12, which is 1/2 cup.
A rope is 5/6 metre long. How many complete 1/6-metre pieces can you cut, assuming no cutting loss?;5|6|1/5|5/36;Count how many sixths fit in the available length.;Five pieces measuring one sixth fit into five sixths: (5/6) ÷ (1/6) = 5.
A tank was 3/4 full. Water equal to 1/3 of the tank's total capacity was drained. What fraction of the tank's total capacity is still filled?;5/12|1/2|2/7|7/12;Both fractions refer to the whole tank. Use twelfths.;The tank held 9/12 of its capacity and lost 4/12. The difference is 5/12.
One third of a group's members cycle to class. Of those cyclists, 3/5 wear blue jackets. What fraction of the whole group cycle in blue jackets?;1/5|4/8|3/8|5/9;The second fraction applies only to the cyclists.;Three fifths of one third is (3/5) × (1/3) = 3/15 = 1/5 of the whole group.
A trail has two stages. You finish 3/8 of the whole trail in stage one and 1/2 of the whole trail in stage two. What fraction is still unfinished?;1/8|7/8|3/16|1/4;Convert to eighths and compare the finished portion with one whole.;Half the trail is 4/8. Finishing 3/8 + 4/8 = 7/8 leaves 1/8.
""",
"decimals": """
In 8.472, what is the value of the digit 7?;0.07|0.7|7|0.007;Count the places to the right of the decimal point.;Seven is in the hundredths place, so its value is seven hundredths, or 0.07.
Which number is largest: 0.507, 0.57, 0.075, or 0.509?;0.57|0.507|0.075|0.509;Write them all to three decimal places.;With matching places, 0.570 is larger than 0.509, 0.507, and 0.075.
A gift weighs 1.25 kg before packing. The empty box weighs 0.4 kg. What is the packed weight in kilograms?;1.65|1.29|5.25|0.85;Read 0.4 as 0.40 before lining up the places.;Adding 1.25 kg and 0.40 kg gives 1.65 kg.
A bottle holds 2 litres. You pour out 0.35 litre. How many litres remain?;1.65|1.75|2.35|0.35;Write the starting volume with two decimal places.;2.00 − 0.35 = 1.65 litres remain.
Round 4.286 to the nearest hundredth.;4.29|4.28|4.3|4.286;The digit just to the right of the hundredths place decides the rounding.;The thousandths digit is 6, so the hundredths digit rounds up from 8 to 9: 4.29.
One notebook costs 2.35 units. What do 4 notebooks cost in units?;9.40|8.35|9.04|94.0;Separate the price into 2 units and 0.35 unit.;Four times 2 is 8, and four times 0.35 is 1.40. Together that is 9.40.
A path is 0.72 km long. How many metres is that? Use 1 km = 1,000 m.;720|72|7.2|7200;A metre is smaller than a kilometre, so the numerical measure grows.;0.72 × 1,000 = 720 metres.
Six teammates share a 4.8-litre jug equally. How many litres does each receive?;0.8|8|0.08|1.25;Think of the whole jug as tenths of a litre.;4.8 litres is 48 tenths. Each person gets 8 tenths, or 0.8 litre.
How many strips of 0.24 metre fit in 1.2 metres, with no length lost?;5|0.5|50|2;Express both lengths in centimetres.;1.2 metres is 120 cm and 0.24 metre is 24 cm. Since 120 ÷ 24 = 5, five strips fit.
A walker completes 0.6 of a 0.7-kilometre route. How many kilometres did the walker cover?;0.42|4.2|0.042|1.3;Think of six tenths of seven tenths.;(6/10) × (7/10) = 42/100, so the walker covered 0.42 km.
A runner's lap times are 3.4, 3.55, and 3.25 minutes. What is the mean time in minutes?;3.4|3.5|3.25|10.2;Sum all three lap times, then divide by the count of laps.;3.40 + 3.55 + 3.25 = 10.20 minutes. Dividing by 3 gives 3.40 minutes.
A 12.5-metre roll supplies three lengths of 2.75 metres. How many metres are left?;4.25|9.75|8.25|4.75;Find the combined length of all three cuts before subtracting.;The cuts total 3 × 2.75 = 8.25 metres. The remainder is 12.50 − 8.25 = 4.25 metres.
""",
"percentages": """
A garden has 100 seedlings. Twelve are basil. What percentage of the seedlings are basil?;12|0.12|88|120;A percent compares a part with one hundred.;Twelve of every hundred means 12%.
What is 25% of 80 tokens?;20|25|55|5;Think of twenty-five per hundred as a familiar fraction.;25% is one quarter. One quarter of 80 is 20.
Which decimal is equal to 7%?;0.07|0.7|7|0.007;Write the rate as a fraction with denominator 100.;7% is 7/100, or 0.07.
A reading goal is 60 pages. You have read 30. What percentage of the goal is complete?;50|30|60|2;Compare pages read with pages planned.;30 ÷ 60 = 0.5. Multiplying by 100 expresses that share as 50%.
A 240-unit jacket is discounted by 15%. What is the discount amount in units?;36|204|24|15;Find 10% and 5% separately, then combine them.;10% of 240 is 24 and 5% is 12. The discount is 24 + 12 = 36 units.
A café adds an 8% service charge to a bill of 50 units. What is the total in units?;54|4|58|46;Add the charge to the bill rather than reporting the charge alone.;8% of 50 is 4. The total is 50 + 4 = 54 units.
Eighteen of a club's 24 members attended a meeting. What percentage attended?;75|25|18|80;Simplify the ratio of attendees to all members.;18/24 = 3/4. Three quarters of 100% is 75%.
An audience grows from 40 people to 50. What is the percentage increase relative to the original audience?;25|20|10|125;Divide the change by the original number, not the final number.;The increase is 10. Relative to 40 that is 10/40 = 0.25, or 25%.
After a 20% discount a lamp costs 64 units. What was its original price in units?;80|76.8|51.2|84;Think about what share of the original price is still being paid.;The sale price is 80% of the original. Divide 64 by 0.80 to recover 80 units.
A bag priced at 150 units goes up by 10% and then down by 10% of the new price. What is the final price in units?;148.5|150|147|135;The second change uses a different starting amount.;The price rises to 150 × 1.10 = 165, then falls to 165 × 0.90 = 148.5.
A tank level falls from 80% full to 62% full. How many percentage points did it fall?;18|22.5|38|142;A difference in percentage points compares the two percentages directly.;Subtract 62 from 80. The fall is 18 percentage points, not a relative percent decrease.
A fund has collected 420 units, which is 35% of its target. What is the target in units?;1200|147|785|980;Find the whole given one part and the rate.;If 0.35 × target = 420, then target = 420 ÷ 0.35 = 1,200 units.
""",
"algebra": """
If n = 6, what is the value of 3n + 2?;20|30|11|18;Replace n with its value before applying the operations.;3n means 3 × n. With n = 6, the expression is 3 × 6 + 2 = 20.
A number plus 9 equals 21. What is the number?;12|30|9|3;Undo the addition by applying its opposite.;Subtracting 9 from both sides gives 21 − 9 = 12.
If 5x = 35, what is x?;7|30|40|175;Read 5x as five equal groups of x.;Divide both sides by 5. Since 35 ÷ 5 = 7, x = 7.
A recipe uses 2 cups of rice per batch, plus 1 extra cup for a side dish. How many cups does making b = 4 batches plus the side dish require?;9|12|8|6;Write the cups for the batches and then include the one-time extra.;The total is 2b + 1. For four batches, that is 2 × 4 + 1 = 9 cups.
Solve 4x − 3 = 17. What is x?;5|3.5|14|20;Undo the subtraction before dividing.;Adding 3 to both sides gives 4x = 20. Dividing by 4 gives x = 5.
The expression 7a − 2a + a simplifies to ka. What is k?;6|5|10|4;All three terms count copies of the same variable.;7 − 2 + 1 = 6, so the expression is 6a.
If t = −2, what is t × t + 3?;7|-1|1|-7;Substitute t in both places, keeping the negative signs.;The product of two negative twos is +4. Adding 3 gives 7.
A number sequence starts 5, 9, 13, 17 and continues by adding the same amount. What is its sixth term?;25|21|29|24;Count the starting 5 as term one.;Each step adds 4. The fifth term is 21 and the sixth is 25.
Solve 3(x + 2) = 27. What is x?;7|9|11|25;Treat the parentheses as one quantity at first.;Dividing both sides by 3 gives x + 2 = 9. Subtracting 2 gives x = 7.
A club charges 12 units to join and then 4 units for each visit. Another club charges 6 per visit with no joining fee. After how many visits are the total costs equal?;6|2|3|12;Equate the one-time fee plus visit costs to the other club's total.;Writing v for visits gives 12 + 4v = 6v. Subtract 4v to get 12 = 2v, so v = 6.
The sum of three consecutive whole numbers is 48. What is the smallest number?;15|16|17|14;Express the second and third numbers using the smallest number.;For smallest number x, the sum is x + (x + 1) + (x + 2) = 3x + 3. Set it to 48 to get 3x = 45, so x = 15.
A poster printer charges a setup fee plus 2 units per poster. For 9 posters the total is 31 units. What is the setup fee in units?;13|22|18|11;Separate the fixed and per-poster parts of the price.;Nine posters contribute 9 × 2 = 18 units. Removing that from 31 leaves a 13-unit setup fee.
""",
"geometry": """
A rectangular garden is 8 metres long and 3 metres wide. What is its perimeter in metres?;22|24|11|16;Follow all four sides around the boundary.;Two sides are 8 m and two are 3 m. Their sum is 8 + 3 + 8 + 3 = 22 m.
A rectangular tile is 7 cm long and 4 cm wide. What is its area in square centimetres?;28|22|11|56;Count the unit squares in equal rows.;The tile covers 7 × 4 = 28 unit squares, so its area is 28 square centimetres.
A square frame has perimeter 36 cm. What is one side length in centimetres?;9|6|18|12;All four sides have the same length.;Divide 36 cm by four equal sides to get 9 cm per side.
A right angle is split into two angles. One is 34 degrees. What is the other in degrees?;56|146|124|68;The two parts together form 90 degrees.;90 − 34 = 56 degrees.
A triangular banner has base 10 cm and perpendicular height 7 cm. What is its area in square centimetres?;35|70|17|34;A triangle takes half the area of its matching rectangle.;The matching rectangle has area 10 × 7 = 70. Half of 70 is 35 square centimetres.
A circle has radius 6 cm. What is its diameter in centimetres?;12|3|36|6;Trace from one edge through the centre to the opposite edge.;A diameter spans two radii. Two times 6 cm is 12 cm.
A rectangular box is 4 cm long, 3 cm wide, and 5 cm tall. What is its volume in cubic centimetres?;60|12|47|24;Calculate one layer of unit cubes, then count the layers.;The base holds 4 × 3 = 12 cubes per layer. Five layers give 60 cubic centimetres.
Two interior angles of a triangle are 48 and 67 degrees. What is the third angle in degrees?;65|115|75|55;The three interior angles add up to a straight angle.;48 + 67 = 115 degrees. The remaining 180 − 115 = 65 degrees.
A floor plan is a 9 m by 6 m rectangle, except for a missing 2 m by 3 m rectangular corner. How many square metres of floor remain?;48|54|60|42;Work with the area of the full outline and the missing area.;The full rectangle covers 9 × 6 = 54 square metres. Removing 2 × 3 = 6 leaves 48.
A photo is 12 cm by 8 cm. A print doubles both dimensions. By what factor does the area increase?;4|2|8|3;Compare the products of the two side lengths before and after scaling.;The original area is 96 square centimetres and the larger is 24 × 16 = 384. The ratio 384 ÷ 96 is 4.
A rectangle has perimeter 30 cm and length 9 cm. What is its width in centimetres?;6|12|21|3;Half the perimeter is the sum of one length and one width.;Length plus width is 30 ÷ 2 = 15 cm. Subtracting the 9 cm length leaves 6 cm.
A shelf is 1 metre wide and 30 centimetres deep. What is its area in square centimetres?;3000|30|300|130;Convert the width to centimetres before calculating area.;One metre is 100 cm. The rectangular shelf covers 100 × 30 = 3,000 square centimetres.
"""}

def build():
    skills = [dict(zip(("id","title","description","prerequisites","lesson"), x)) for x in SKILLS]
    questions = []
    for s in skills:
        sid = s["id"]
        # Balanced positions within a skill and level; not shared across skills.
        rng = random.Random("skillpath-v1/" + sid)
        rows = BANK[sid].strip().splitlines()
        for start in range(0, len(rows), 4):
            positions = list(range(4))
            rng.shuffle(positions)
            for i, row in enumerate(rows[start:start + 4]):
                prompt, option_text, hint, explanation = row.split(";")
                answer, *distractors = option_text.split("|")
                pos = positions[i]
                rng.shuffle(distractors)
                distractors.insert(pos, answer)
                questions.append(dict(id=f"{sid}-{start+i+1:02d}", skill_id=sid,prompt=prompt,
                    choices=distractors,correct_choice=pos,explanation=explanation,hint=hint,
                    difficulty=("foundation","practice","challenge")[start//4]))
    return {"skills": skills, "questions": questions}

if __name__ == "__main__":
    (ROOT / "curriculum.json").write_text(json.dumps(build(),ensure_ascii=False,indent=2) + "\n",encoding="utf-8")
