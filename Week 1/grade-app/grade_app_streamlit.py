import streamlit as st

st.set_page_config(page_title="Student Grade Manager", page_icon="🎓", layout="wide")

# Dashboard styling
st.markdown("""
<style>
.dashboard-header {
    background: linear-gradient(120deg, #14243e, #2563eb);
    padding: 28px; border-radius: 16px; color: white;
    margin-bottom: 24px;
}
.dashboard-header h1 {color: white; margin: 0; padding: 0;}
.dashboard-header p {color: #dbeafe; margin: 8px 0 0;}
[data-testid="stMetric"] {
    border: 1px solid #94a3b855; border-radius: 12px;
    padding: 18px; border-top: 4px solid #2563eb;
}
</style>
<div class="dashboard-header">
<h1>🎓 Student Grade Manager</h1>
<p>Academic Performance Dashboard | Manage, Track and Analyze</p>
</div>
""", unsafe_allow_html=True)

# Original grading logic
def get_grade(mark):
    if mark >= 90:
        return "A"
    elif mark >= 80:
        return "B"
    elif mark >= 70:
        return "C"
    elif mark >= 60:
        return "D"
    else:
        return "E"

# Retain student records across reruns
if "students" not in st.session_state:
    st.session_state.students = []

st.subheader("👤 Add New Student")
with st.form("add_student", clear_on_submit=True):
    col1, col2 = st.columns(2)
    name = col1.text_input("Student Name", placeholder="Enter student name")
    mark = col2.number_input("Mark (0–100)", min_value=0, max_value=100, step=1)
    submit = st.form_submit_button("＋ Add Student", type="primary", use_container_width=True)

    if submit:
        if not name.strip():
            st.error("Please enter the student name")
        else:
            st.session_state.students.append({
                "Name": name.strip(), "Mark": mark, "Grade": get_grade(mark)
            })
            st.success("Student added successfully!")

students = st.session_state.students
st.subheader("📈 Class Overview")
col1, col2, col3, col4 = st.columns(4)
col1.metric("👥 Total Students", len(students))

if students:
    marks = [student["Mark"] for student in students]
    col2.metric("📊 Class Average", f"{sum(marks) / len(marks):.2f}")
    col3.metric("🏆 Highest Mark", max(marks))
    col4.metric("📉 Lowest Mark", min(marks))

    st.divider()
    st.subheader("📋 Student Records")
    st.table(students)

    # Visual performance table with progress bars and grade colors
    colors = {"A": "green", "B": "blue", "C": "orange", "D": "violet", "E": "red"}
    st.subheader("🎯 Performance Breakdown")
    for student in students:
        left, middle, right = st.columns([2, 4, 1])
        left.write(student["Name"])
        middle.progress(student["Mark"], text=f'{student["Mark"]}/100')
        right.markdown(f':{colors[student["Grade"]]}[**Grade {student["Grade"]}**]')

    st.subheader("📊 Student Performance Chart")
    # Number each record so duplicate student names remain separate in the chart
    chart_data = [{"Student": f'{i + 1}. {s["Name"]}', "Mark": s["Mark"]}
                  for i, s in enumerate(students)]
    st.bar_chart(chart_data, x="Student", y="Mark", color="#2563eb")
else:
    col2.metric("📊 Class Average", "—")
    col3.metric("🏆 Highest Mark", "—")
    col4.metric("📉 Lowest Mark", "—")
    st.info("Add your first student to view class performance.")

st.divider()
st.caption("Student Grade Manager | Powered by Python & Streamlit")
