from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
import os
import json
import re




load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")




client = genai.Client(api_key=GEMINI_API_KEY)




app = Flask(__name__)




@app.route("/")
def home():
    return render_template("index.html")




@app.route("/generate", methods=["POST"])
def generate_mcqs():

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "error": "No data received"
            }), 400


        subject = data.get("subject", "").strip()
        topic = data.get("topic", "").strip()



        if not subject or not topic:

            return jsonify({
                "error": "Subject and topic are required"
            }), 400



        prompt = f"""
You are an educational AI quiz generator.

Generate exactly 5 multiple-choice questions.

Subject: {subject}
Topic: {topic}

IMPORTANT RULES:

1. Questions must be directly related to the given subject and topic.
2. Questions must be factually correct.
3. Each question must have exactly 4 options.
4. There must be exactly ONE correct option.
5. The correct option must be one of the four options.
6. Do not repeat questions.
7. Cover different concepts from the topic.
8. Difficulty should be suitable for a student.
9. Return ONLY valid JSON.
10. Do not use Markdown.
11. Do not add explanations.
12. correct_option MUST be an INTEGER.
13. correct_option must be:
   0 for the first option
   1 for the second option
   2 for the third option
   3 for the fourth option.

Return exactly this format:

[
    {{
        "question": "Question text",
        "options": [
            "Option A",
            "Option B",
            "Option C",
            "Option D"
        ],
        "correct_option": 0
    }}
]
"""




        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )




        text = response.text.strip()


        print("\n================ GEMINI RESPONSE ================\n")
        print(text)
        print("\n===================================================\n")




        text = re.sub(r"```json\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"```\s*", "", text)

        text = text.strip()




        questions = json.loads(text)




        if not isinstance(questions, list):

            raise ValueError(
                "Gemini did not return a list"
            )


        valid_questions = []




        for q in questions:

            if not isinstance(q, dict):
                continue


            question = q.get("question")
            options = q.get("options")
            correct_option = q.get("correct_option")


            # Question validation

            if not isinstance(question, str):
                continue

            if not question.strip():
                continue


            # Options validation

            if not isinstance(options, list):
                continue

            if len(options) != 4:
                continue


            # Make sure all options are strings

            if not all(isinstance(option, str) for option in options):
                continue


            # Correct option validation

            try:

                correct_option = int(correct_option)

            except (TypeError, ValueError):

                continue


            if correct_option not in [0, 1, 2, 3]:
                continue




            correct_answer = options[correct_option]




            valid_questions.append({

                "question": question.strip(),

                "options": [
                    option.strip()
                    for option in options
                ],

                "answer": correct_answer.strip(),

                "correct_option": correct_option

            })




        if len(valid_questions) < 5:

            raise ValueError(
                "Gemini returned fewer than 5 valid questions"
            )




        valid_questions = valid_questions[:5]




        return jsonify(valid_questions)




    except json.JSONDecodeError as e:

        print("\nJSON ERROR:", str(e))

        return jsonify({

            "error":
            "AI returned an invalid response. Please try again."

        }), 500




    except Exception as e:

        print("\nGENERATE ERROR:", str(e))

        return jsonify({

            "error":
            "Something went wrong while generating the quiz."

        }), 500




@app.route("/submit", methods=["POST"])
def submit_quiz():

    try:

        data = request.get_json()


        if not data:

            return jsonify({
                "error": "No quiz data received"
            }), 400


        questions = data.get("questions", [])
        answers = data.get("answers", {})



        if not isinstance(questions, list):

            return jsonify({
                "error": "Invalid questions data"
            }), 400


        if not isinstance(answers, dict):

            return jsonify({
                "error": "Invalid answers data"
            }), 400


        score = 0

        results = []



        for i, question in enumerate(questions):


            # Get correct answer

            correct_answer = question.get("answer", "")


            # Get user's selected answer

            user_answer = answers.get(str(i))



            if isinstance(correct_answer, str):

                correct_answer = correct_answer.strip()


            if isinstance(user_answer, str):

                user_answer = user_answer.strip()



            is_correct = (

                user_answer is not None

                and

                user_answer != ""

                and

                user_answer == correct_answer

            )



            if is_correct:

                score += 1


                results.append({

                    "question": i + 1,

                    "correct": True,

                    "your_answer": user_answer,

                    "correct_answer": correct_answer

                })


            else:

                results.append({

                    "question": i + 1,

                    "correct": False,

                    "your_answer":

                        user_answer
                        if user_answer
                        else "Not answered",

                    "correct_answer": correct_answer

                })



        total = len(questions)



        if total > 0:

            percentage = round(
                (score / total) * 100
            )

        else:

            percentage = 0



        return jsonify({

            "score": score,

            "total": total,

            "percentage": percentage,

            "results": results

        })



    except Exception as e:

        print("\nSUBMIT ERROR:", str(e))

        return jsonify({

            "error":
            "Unable to submit quiz."

        }), 500



if __name__ == "__main__":

    app.run(

        debug=True,

        host="127.0.0.1",

        port=5000

    )