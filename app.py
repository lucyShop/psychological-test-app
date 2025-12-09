from flask import Flask, render_template, request, jsonify, session, redirect, url_for, g
import mysql.connector
from mysql.connector import Error, pooling
from config import Config
import uuid
import pymysql
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, g, flash


pymysql.install_as_MySQLdb()

app = Flask(__name__)
app.config.from_object(Config)

# 创建数据库连接池
connection_pool = None

# MySQL配置（如果Config中有这些属性）
# app.py 顶部数据库配置部分
try:
    app.config['MYSQL_HOST'] = Config.MYSQL_HOST
    app.config['MYSQL_USER'] = Config.MYSQL_USER
    app.config['MYSQL_PASSWORD'] = Config.MYSQL_PASSWORD
    app.config['MYSQL_DB'] = Config.MYSQL_DB  # 应该从Config读取
    # 尝试获取MYSQL_CURSORCLASS，如果没有则使用默认值
    if hasattr(Config, 'MYSQL_CURSORCLASS'):
        app.config['MYSQL_CURSORCLASS'] = Config.MYSQL_CURSORCLASS
    else:
        app.config['MYSQL_CURSORCLASS'] = 'DictCursor'  # 默认值
except AttributeError as e:
    print(f"⚠️ 配置加载警告: {e}")
    # 设置默认值 - 修改为正确的数据库名
    app.config['MYSQL_HOST'] = 'localhost'
    app.config['MYSQL_USER'] = 'root'
    app.config['MYSQL_PASSWORD'] = ''
    app.config['MYSQL_DB'] = 'psychological_tests'  # 改为正确的复数形式
    app.config['MYSQL_CURSORCLASS'] = 'DictCursor'


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            return '无权访问', 403
        return f(*args, **kwargs)
    return decorated_function


def init_connection_pool():
    """初始化数据库连接池"""
    global connection_pool
    try:
        connection_pool = pooling.MySQLConnectionPool(
            pool_name="mypool",
            pool_size=5,
            pool_reset_session=True,
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB']
        )
        print("✅ 数据库连接池初始化成功")
        return True
    except Error as e:
        print(f"❌ 数据库连接池初始化失败: {e}")
        return False


def get_db():
    """获取数据库连接"""
    if 'db' not in g:
        try:
            if connection_pool is None:
                if not init_connection_pool():
                    return None
            # 从连接池获取连接
            g.db = connection_pool.get_connection()
            return g.db
        except Error as e:
            print(f"❌ 获取数据库连接失败: {e}")
            return None
    return g.db


def close_db(e=None):
    """关闭数据库连接"""
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()

# 在应用上下文中注册关闭函数
@app.teardown_appcontext
def teardown_db(e=None):
    close_db(e)

# 初始化连接池
init_connection_pool()


# ==================== 用户认证相关路由 ====================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        conn = get_db()
        if not conn:
            return render_template('login.html', error='数据库连接失败')

        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']

            cursor = conn.cursor()
            cursor.execute("UPDATE users SET last_login = NOW() WHERE id = %s", (user['id'],))
            conn.commit()
            cursor.close()

            if 'session_id' in session:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE user_tests 
                    SET user_id = %s 
                    WHERE user_session_id = %s AND user_id IS NULL
                """, (user['id'], session['session_id']))
                conn.commit()
                cursor.close()

            return redirect(request.args.get('next') or url_for('index'))

        return render_template('login.html', error='用户名或密码错误')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            return render_template('register.html', error='两次输入的密码不一致')

        if len(password) < 6:
            return render_template('register.html', error='密码长度至少6位')

        conn = get_db()
        if not conn:
            return render_template('register.html', error='数据库连接失败')

        cursor = conn.cursor()

        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            cursor.close()
            return render_template('register.html', error='用户名已存在')

        if email:
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                cursor.close()
                return render_template('register.html', error='邮箱已注册')

        password_hash = generate_password_hash(password)
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, role) 
            VALUES (%s, %s, %s, 'user')
        """, (username, email, password_hash))

        user_id = cursor.lastrowid
        conn.commit()
        cursor.close()

        session['user_id'] = user_id
        session['username'] = username
        session['role'] = 'user'

        return redirect(url_for('index'))

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/profile')
@login_required
def profile():
    conn = get_db()
    if not conn:
        return "数据库连接失败", 500

    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, username, email, role, created_at, last_login FROM users WHERE id = %s",
                   (session['user_id'],))
    user = cursor.fetchone()

    cursor.execute("""
        SELECT ut.*, pt.title, rt.type_name
        FROM user_tests ut
        JOIN psychological_tests pt ON ut.test_id = pt.id
        LEFT JOIN result_types rt ON ut.result_type_id = rt.id
        WHERE ut.user_id = %s
        ORDER BY ut.completed_at DESC
        LIMIT 10
    """, (session['user_id'],))
    test_history = cursor.fetchall()

    cursor.close()

    return render_template('profile.html', user=user, test_history=test_history)


@app.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if new_password != confirm_password:
            return render_template('change_password.html', error='两次输入的新密码不一致')

        if len(new_password) < 6:
            return render_template('change_password.html', error='新密码长度至少6位')

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT password_hash FROM users WHERE id = %s", (session['user_id'],))
        user = cursor.fetchone()

        if not user or not check_password_hash(user['password_hash'], current_password):
            cursor.close()
            return render_template('change_password.html', error='当前密码不正确')

        new_password_hash = generate_password_hash(new_password)
        cursor.execute("""
            UPDATE users SET password_hash = %s WHERE id = %s
        """, (new_password_hash, session['user_id']))

        conn.commit()
        cursor.close()

        session.clear()
        flash('密码已修改，请重新登录')
        return redirect(url_for('login'))

    return render_template('change_password.html')

@app.route('/')
def index():
    """首页 - 显示所有测试"""
    try:
        conn = get_db()
        if not conn:
            return render_template('index.html', tests=get_mock_tests(), categories=[])

        cursor = conn.cursor(dictionary=True)

        # 获取测试列表
        cursor.execute('''
            SELECT pt.*, tc.name as category_name 
            FROM psychological_tests pt
            LEFT JOIN test_categories tc ON pt.category_id = tc.id
            ORDER BY pt.created_at DESC
        ''')
        tests = cursor.fetchall()

        # 获取分类
        cursor.execute('SELECT * FROM test_categories')
        categories = cursor.fetchall()

        cursor.close()

        return render_template('index.html', tests=tests, categories=categories)

    except Error as e:
        print(f"数据库查询错误: {e}")
        return render_template('index.html', tests=get_mock_tests(), categories=[])


def get_mock_tests():
    """获取模拟测试数据"""
    return [
        {
            'id': 1,
            'title': 'MBTI性格类型测试',
            'description': '迈尔斯-布里格斯类型指标，帮助您了解自己的性格类型',
            'category_name': '性格测试',
            'questions_count': 10,
            'estimated_time': 5
        },
        {
            'id': 2,
            'title': '抑郁自评量表',
            'description': '评估近期抑郁情绪状态',
            'category_name': '情绪评估',
            'questions_count': 10,
            'estimated_time': 5
        },
        {
            'id': 3,
            'title': '霍兰德职业兴趣测试',
            'description': '探索适合的职业方向',
            'category_name': '职业倾向',
            'questions_count': 15,
            'estimated_time': 8
        }
    ]


@app.route('/test/<int:test_id>')
def take_test(test_id):
    """开始测试"""
    try:
        conn = get_db()
        if not conn:
            # 如果数据库连接失败，返回模拟测试页面
            return render_template('test.html',
                                   test={'id': test_id, 'title': f'测试{test_id}', 'description': '示例测试'},
                                   questions=get_mock_questions())

        cursor = conn.cursor(dictionary=True)

        # 获取测试信息
        cursor.execute('''
            SELECT pt.*, tc.name as category_name 
            FROM psychological_tests pt
            LEFT JOIN test_categories tc ON pt.category_id = tc.id
            WHERE pt.id = %s
        ''', (test_id,))
        test = cursor.fetchone()

        if not test:
            # 如果测试不存在，使用模拟数据
            test = {
                'id': test_id,
                'title': f'测试{test_id}',
                'description': '这是一个示例测试',
                'category_name': '示例分类',
                'questions_count': 5,
                'estimated_time': 5
            }
            questions = get_mock_questions()
        else:
            # 获取测试问题
            cursor.execute('''
                SELECT q.*, 
                       GROUP_CONCAT(
                           CONCAT(o.id, ':', o.option_text, ':', o.score_value) 
                           ORDER BY o.option_order
                           SEPARATOR '|'
                       ) as options_list,
                       so.min_value, so.max_value, so.min_label, so.max_label
                FROM questions q
                LEFT JOIN options o ON q.id = o.question_id
                LEFT JOIN scale_options so ON q.id = so.question_id
                WHERE q.test_id = %s
                GROUP BY q.id
                ORDER BY q.question_order
            ''', (test_id,))
            questions = cursor.fetchall()

            # 处理选项数据
            processed_questions = []
            for q in questions:
                question_dict = dict(q)
                if q['options_list']:
                    options = []
                    for opt in q['options_list'].split('|'):
                        opt_id, opt_text, score = opt.split(':', 2)
                        options.append({
                            'id': int(opt_id),
                            'text': opt_text,
                            'score': int(score)
                        })
                    question_dict['options'] = options
                processed_questions.append(question_dict)

            questions = processed_questions

        cursor.close()

        # 生成用户会话ID
        if 'session_id' not in session:
            session['session_id'] = str(uuid.uuid4())

        return render_template('test.html', test=test, questions=questions)

    except Error as e:
        print(f"测试页面数据库错误: {e}")
        # 返回模拟数据
        return render_template('test.html',
                               test={'id': test_id, 'title': f'测试{test_id}', 'description': '示例测试'},
                               questions=get_mock_questions())


def get_mock_questions():
    """获取模拟问题数据"""
    return [
        {
            'id': 1,
            'question_text': '示例问题1: 在社交聚会中，您通常：',
            'question_type': 'single_choice',
            'options': [
                {'id': 1, 'text': '主动与陌生人交谈，认识新朋友', 'score': 3},
                {'id': 2, 'text': '与认识的人交谈，但不主动接触陌生人', 'score': 2},
                {'id': 3, 'text': '等待别人先跟我说话', 'score': 1},
                {'id': 4, 'text': '尽量避开，找个安静的地方', 'score': 0}
            ]
        },
        {
            'id': 2,
            'question_text': '示例问题2: 您更倾向于认为自己是：',
            'question_type': 'single_choice',
            'options': [
                {'id': 5, 'text': '务实和现实的人', 'score': 2},
                {'id': 6, 'text': '富有想象力和创新精神的人', 'score': 3},
                {'id': 7, 'text': '逻辑和分析能力强的人', 'score': 2},
                {'id': 8, 'text': '敏感和善解人意的人', 'score': 3}
            ]
        }
    ]


@app.route('/submit_test/<int:test_id>', methods=['POST'])
def submit_test(test_id):
    """提交测试答案"""
    try:
        print(f"🔍 开始提交测试 {test_id}")
        print(f"🔍 会话ID: {session.get('session_id')}")
        print(f"🔍 用户ID: {session.get('user_id')}")  # 添加调试信息

        data = request.json
        answers = data.get('answers', [])
        print(f"🔍 收到 {len(answers)} 个答案")

        conn = get_db()
        if not conn:
            print("❌ 数据库连接失败")
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        print(f"✅ 数据库连接成功，当前数据库: {conn.database}")

        # 检查表是否存在
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES LIKE 'user_tests'")
        table_exists = cursor.fetchone()

        if not table_exists:
            print("❌ user_tests 表不存在")
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            print(f"🔍 当前数据库中的表: {tables}")
            cursor.close()
            return jsonify({'success': False, 'error': 'user_tests 表不存在'}), 500

        cursor = conn.cursor(dictionary=True)

        # 计算总分
        total_score = sum(answer.get('score', 0) for answer in answers)
        print(f"🔍 计算总分: {total_score}")

        # 保存用户测试记录 - 修复：添加 user_id
        session_id = session.get('session_id', str(uuid.uuid4()))
        user_id = session.get('user_id')  # 获取当前登录用户的ID

        if 'session_id' not in session:
            session['session_id'] = session_id

        print(f"🔍 使用会话ID: {session_id}")
        print(f"🔍 当前用户ID: {user_id}")

        # 检查 user_id 是否存在，如果存在则使用，否则为 NULL
        if user_id:
            cursor.execute('''
                INSERT INTO user_tests (test_id, user_id, user_session_id, total_score)
                VALUES (%s, %s, %s, %s)
            ''', (test_id, user_id, session_id, total_score))
            print(f"✅ 已设置用户ID: {user_id}")
        else:
            cursor.execute('''
                INSERT INTO user_tests (test_id, user_session_id, total_score)
                VALUES (%s, %s, %s)
            ''', (test_id, session_id, total_score))
            print("⚠️ 用户未登录，测试记录未关联用户")

        user_test_id = cursor.lastrowid
        print(f"🔍 创建用户测试记录 ID: {user_test_id}")

        # 保存每个答案
        for i, answer in enumerate(answers):
            print(f"🔍 保存第 {i + 1} 个答案: {answer}")
            cursor.execute('''
                INSERT INTO user_answers (user_test_id, question_id, option_id, scale_value, score)
                VALUES (%s, %s, %s, %s, %s)
            ''', (
                user_test_id,
                answer.get('question_id'),
                answer.get('option_id'),
                answer.get('scale_value'),
                answer.get('score', 0)
            ))

        # 获取测试结果类型
        cursor.execute('''
            SELECT * FROM result_types 
            WHERE test_id = %s AND %s BETWEEN min_score AND max_score
            ORDER BY min_score
        ''', (test_id, total_score))
        result = cursor.fetchone()

        if result:
            print(f"🔍 找到结果类型: {result['type_name']}")
            # 更新测试记录的结果类型
            cursor.execute('''
                UPDATE user_tests 
                SET result_type_id = %s 
                WHERE id = %s
            ''', (result['id'], user_test_id))

        conn.commit()
        cursor.close()

        print(f"✅ 提交成功，用户测试ID: {user_test_id}")

        return jsonify({
            'success': True,
            'user_test_id': user_test_id,
            'total_score': total_score,
            'result': dict(result) if result else None
        })

    except Exception as e:
        print(f"❌ 提交测试时发生错误: {str(e)}")
        import traceback
        print(f"🔍 错误堆栈:\n{traceback.format_exc()}")

        if 'conn' in locals() and conn and hasattr(conn, 'is_connected') and conn.is_connected():
            conn.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/result/<int:user_test_id>')
def show_result(user_test_id):
    """显示测试结果"""
    conn = get_db()
    if not conn:
        return "数据库连接失败", 500

    cursor = conn.cursor(dictionary=True)

    # 获取测试结果
    cursor.execute('''
        SELECT ut.*, rt.type_name, rt.description, rt.recommendation,
               pt.title as test_title, pt.description as test_description
        FROM user_tests ut
        JOIN psychological_tests pt ON ut.test_id = pt.id
        LEFT JOIN result_types rt ON ut.result_type_id = rt.id
        WHERE ut.id = %s
    ''', (user_test_id,))

    result = cursor.fetchone()

    if not result:
        cursor.close()
        return "结果不存在", 404

    # 获取用户答案详情
    cursor.execute('''
        SELECT ua.*, q.question_text, o.option_text
        FROM user_answers ua
        JOIN questions q ON ua.question_id = q.id
        LEFT JOIN options o ON ua.option_id = o.id
        WHERE ua.user_test_id = %s
        ORDER BY q.question_order
    ''', (user_test_id,))

    answers = cursor.fetchall()
    cursor.close()

    return render_template('result.html', result=result, answers=answers)


# ==================== 管理员相关路由 ====================
@app.route('/admin')
@admin_required
def admin_dashboard():
    """管理员面板"""
    conn = get_db()
    if not conn:
        return "数据库连接失败", 500

    cursor = conn.cursor(dictionary=True)

    cursor.execute('SELECT COUNT(*) as test_count FROM psychological_tests')
    test_count = cursor.fetchone()['test_count']

    cursor.execute('SELECT COUNT(*) as user_test_count FROM user_tests')
    user_test_count = cursor.fetchone()['user_test_count']

    cursor.execute('''
        SELECT pt.title, COUNT(ut.id) as completion_count
        FROM psychological_tests pt
        LEFT JOIN user_tests ut ON pt.id = ut.test_id
        GROUP BY pt.id
        ORDER BY completion_count DESC
    ''')
    test_stats = cursor.fetchall()

    cursor.close()

    return render_template('dashboard.html',
                           test_count=test_count,
                           user_test_count=user_test_count,
                           test_stats=test_stats)

@app.route('/admin/users')
@admin_required
def manage_users():
    """管理用户"""
    conn = get_db()
    if not conn:
        return "数据库连接失败", 500

    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT id, username, email, role, created_at, last_login 
        FROM users ORDER BY created_at DESC
    """)
    users = cursor.fetchall()
    cursor.close()

    return render_template('admin_users.html', users=users)

@app.route('/admin/create_user', methods=['GET', 'POST'])
@admin_required
def create_user():
    """管理员创建用户"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'user')

        if not username or not password:
            return render_template('admin_create_user.html', error='用户名和密码不能为空')

        if len(password) < 6:
            return render_template('admin_create_user.html', error='密码长度至少6位')

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            cursor.close()
            return render_template('admin_create_user.html', error='用户名已存在')

        if email:
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                cursor.close()
                return render_template('admin_create_user.html', error='邮箱已注册')

        password_hash = generate_password_hash(password)
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, role) 
            VALUES (%s, %s, %s, %s)
        """, (username, email, password_hash, role))

        conn.commit()
        cursor.close()

        flash('用户创建成功')
        return redirect(url_for('manage_users'))

    return render_template('admin_create_user.html')


@app.route('/admin/test/<int:test_id>/delete', methods=['DELETE'])
def delete_test(test_id):
    """删除测试"""
    try:
        conn = get_db()
        if not conn:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = conn.cursor(dictionary=True)

        # 检查测试是否存在
        cursor.execute('SELECT * FROM psychological_tests WHERE id = %s', (test_id,))
        test = cursor.fetchone()
        if not test:
            cursor.close()
            return jsonify({'success': False, 'error': '测试不存在'}), 404

        # 删除测试（外键约束会自动删除相关记录）
        cursor.execute('DELETE FROM psychological_tests WHERE id = %s', (test_id,))
        conn.commit()
        cursor.close()

        return jsonify({'success': True, 'message': '测试删除成功'})

    except Exception as e:
        print(f"❌ 删除测试时发生错误: {str(e)}")
        if 'conn' in locals() and conn and hasattr(conn, 'is_connected') and conn.is_connected():
            conn.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500



@app.route('/admin/create_test', methods=['GET', 'POST'])
def create_test():
    """创建新测试"""
    if request.method == 'POST':
        try:
            data = request.json
            conn = get_db()
            if not conn:
                return jsonify({'success': False, 'error': '数据库连接失败'}), 500

            cursor = conn.cursor(dictionary=True)

            # 插入测试
            cursor.execute('''
                INSERT INTO psychological_tests (title, description, category_id, estimated_time)
                VALUES (%s, %s, %s, %s)
            ''', (data['title'], data['description'], data['category_id'], data['estimated_time']))

            test_id = cursor.lastrowid

            # 插入问题
            for q_idx, question in enumerate(data['questions']):
                cursor.execute('''
                    INSERT INTO questions (test_id, question_text, question_type, question_order)
                    VALUES (%s, %s, %s, %s)
                ''', (test_id, question['text'], question['type'], q_idx + 1))

                question_id = cursor.lastrowid

                if question['type'] == 'single_choice':
                    # 插入选项
                    for o_idx, option in enumerate(question['options']):
                        cursor.execute('''
                            INSERT INTO options (question_id, option_text, score_value, option_order)
                            VALUES (%s, %s, %s, %s)
                        ''', (question_id, option['text'], option['score'], o_idx + 1))

                elif question['type'] == 'scale':
                    # 插入量表配置
                    cursor.execute('''
                        INSERT INTO scale_options (question_id, min_value, max_value, min_label, max_label)
                        VALUES (%s, %s, %s, %s, %s)
                    ''', (question_id,
                          question['scale_min'],
                          question['scale_max'],
                          question.get('min_label', ''),
                          question.get('max_label', '')))

            # 插入结果类型
            for result in data['result_types']:
                cursor.execute('''
                    INSERT INTO result_types (test_id, type_name, min_score, max_score, description, recommendation)
                    VALUES (%s, %s, %s, %s, %s, %s)
                ''', (test_id,
                      result['name'],
                      result['min_score'],
                      result['max_score'],
                      result['description'],
                      result.get('recommendation', '')))

            # 更新问题计数
            cursor.execute('''
                UPDATE psychological_tests 
                SET questions_count = %s 
                WHERE id = %s
            ''', (len(data['questions']), test_id))

            conn.commit()
            cursor.close()

            return jsonify({'success': True, 'test_id': test_id})

        except Exception as e:
            if 'conn' in locals() and conn.is_connected():
                conn.rollback()
            return jsonify({'success': False, 'error': str(e)}), 500

    # GET请求 - 显示创建表单
    conn = get_db()
    if not conn:
        return "数据库连接失败", 500

    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM test_categories')
    categories = cursor.fetchall()
    cursor.close()

    return render_template('create_test.html', categories=categories)


@app.route('/api/tests')
def get_tests():
    """API: 获取所有测试"""
    conn = get_db()
    if not conn:
        return jsonify({'tests': get_mock_tests()})

    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT pt.*, tc.name as category_name 
        FROM psychological_tests pt
        LEFT JOIN test_categories tc ON pt.category_id = tc.id
        ORDER BY pt.created_at DESC
    ''')
    tests = cursor.fetchall()
    cursor.close()

    return jsonify({'tests': tests})


@app.route('/api/test/<int:test_id>/stats')
def get_test_stats(test_id):



    """API: 获取测试统计"""
    conn = get_db()
    if not conn:
        return jsonify({'stats': {}, 'distribution': []})

    cursor = conn.cursor(dictionary=True)

    # 基本统计
    cursor.execute('''
        SELECT 
            COUNT(*) as total_completions,
            AVG(total_score) as avg_score,
            MIN(total_score) as min_score,
            MAX(total_score) as max_score
        FROM user_tests
        WHERE test_id = %s
    ''', (test_id,))
    stats = cursor.fetchone()

    # 结果类型分布
    cursor.execute('''
        SELECT rt.type_name, COUNT(ut.id) as count
        FROM user_tests ut
        JOIN result_types rt ON ut.result_type_id = rt.id
        WHERE ut.test_id = %s
        GROUP BY rt.id
        ORDER BY count DESC
    ''', (test_id,))
    distribution = cursor.fetchall()

    cursor.close()

    return jsonify({
        'stats': stats,
        'distribution': distribution
    })


@app.route('/api/test/<int:test_id>/progress')
def get_test_progress(test_id):
    """获取测试进度"""
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({'progress': 0, 'answers': {}})

    conn = get_db()
    if not conn:
        return jsonify({'progress': 0, 'answers': {}})

    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT question_id, option_id, scale_value, score
        FROM user_answers ua
        JOIN user_tests ut ON ua.user_test_id = ut.id
        WHERE ut.test_id = %s AND ut.user_session_id = %s
        AND ut.completed_at IS NULL
        ORDER BY ua.id
    ''', (test_id, session_id))

    answers = cursor.fetchall()
    cursor.close()

    return jsonify({
        'progress': len(answers),
        'answers': [dict(a) for a in answers]
    })


@app.route('/api/test/<int:test_id>/save_progress', methods=['POST'])
def save_test_progress(test_id):
    """保存测试进度"""
    try:
        data = request.json
        session_id = session.get('session_id')

        if not session_id:
            session['session_id'] = str(uuid.uuid4())
            session_id = session['session_id']

        conn = get_db()
        if not conn:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = conn.cursor(dictionary=True)

        # 查找或创建未完成的测试记录
        cursor.execute('''
            SELECT id FROM user_tests 
            WHERE test_id = %s AND user_session_id = %s 
            AND completed_at IS NULL
        ''', (test_id, session_id))

        user_test = cursor.fetchone()

        if not user_test:
            cursor.execute('''
                INSERT INTO user_tests (test_id, user_session_id)
                VALUES (%s, %s)
            ''', (test_id, session_id))
            user_test_id = cursor.lastrowid
        else:
            user_test_id = user_test['id']

        # 删除之前的答案
        cursor.execute('''
            DELETE FROM user_answers 
            WHERE user_test_id = %s
        ''', (user_test_id,))

        # 保存新答案
        for answer in data.get('answers', []):
            cursor.execute('''
                INSERT INTO user_answers (user_test_id, question_id, option_id, scale_value, score)
                VALUES (%s, %s, %s, %s, %s)
            ''', (
                user_test_id,
                answer['question_id'],
                answer.get('option_id'),
                answer.get('scale_value'),
                answer['score']
            ))

        conn.commit()
        cursor.close()

        return jsonify({'success': True, 'user_test_id': user_test_id})

    except Exception as e:
        if 'conn' in locals() and conn.is_connected():
            conn.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/result/<int:user_test_id>/share')
def get_share_data(user_test_id):
    """获取分享数据"""
    conn = get_db()
    if not conn:
        return jsonify({'error': '数据库连接失败'}), 500

    cursor = conn.cursor(dictionary=True)

    cursor.execute('''
        SELECT ut.*, rt.type_name, rt.description,
               pt.title as test_title
        FROM user_tests ut
        JOIN psychological_tests pt ON ut.test_id = pt.id
        LEFT JOIN result_types rt ON ut.result_type_id = rt.id
        WHERE ut.id = %s
    ''', (user_test_id,))

    result = cursor.fetchone()
    cursor.close()

    if not result:
        return jsonify({'error': '结果不存在'}), 404

    return jsonify({
        'title': result['test_title'],
        'score': result['total_score'],
        'type': result['type_name'],
        'description': result['description'],
        'url': request.host_url.rstrip('/') + url_for('show_result', user_test_id=user_test_id)
    })


@app.route('/api/dashboard/stats')
def get_dashboard_stats():
    """获取仪表板统计"""
    conn = get_db()
    if not conn:
        return jsonify({
            'summary': {
                'test_count': 0,
                'user_test_count': 0,
                'unique_users': 0,
                'avg_score': 0,
                'today_tests': 0,
                'today_avg_score': 0
            },
            'popular_tests': [],
            'trend_data': []
        })

    cursor = conn.cursor(dictionary=True)

    # 基础统计
    cursor.execute('SELECT COUNT(*) as test_count FROM psychological_tests')
    test_count = cursor.fetchone()['test_count']

    cursor.execute('SELECT COUNT(*) as user_test_count FROM user_tests')
    user_test_count = cursor.fetchone()['user_test_count']

    cursor.execute('SELECT COUNT(DISTINCT user_session_id) as unique_users FROM user_tests')
    unique_users = cursor.fetchone()['unique_users']

    cursor.execute('SELECT AVG(total_score) as avg_score FROM user_tests WHERE total_score IS NOT NULL')
    avg_score = cursor.fetchone()['avg_score'] or 0

    # 今日统计
    cursor.execute('''
        SELECT COUNT(*) as today_tests,
               AVG(total_score) as today_avg_score
        FROM user_tests
        WHERE DATE(completed_at) = CURDATE()
    ''')
    today_stats = cursor.fetchone()

    # 热门测试
    cursor.execute('''
        SELECT pt.title, COUNT(ut.id) as completions,
               AVG(ut.total_score) as avg_score
        FROM psychological_tests pt
        LEFT JOIN user_tests ut ON pt.id = ut.test_id
        GROUP BY pt.id
        ORDER BY completions DESC
        LIMIT 5
    ''')
    popular_tests = cursor.fetchall()

    # 趋势数据（最近7天）
    cursor.execute('''
        SELECT DATE(completed_at) as date,
               COUNT(*) as count,
               AVG(total_score) as avg_score
        FROM user_tests
        WHERE completed_at >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        GROUP BY DATE(completed_at)
        ORDER BY date
    ''')
    trend_data = cursor.fetchall()

    cursor.close()

    return jsonify({
        'summary': {
            'test_count': test_count,
            'user_test_count': user_test_count,
            'unique_users': unique_users,
            'avg_score': round(avg_score, 1),
            'today_tests': today_stats['today_tests'] if today_stats else 0,
            'today_avg_score': round(
                today_stats['today_avg_score'] if today_stats and today_stats['today_avg_score'] else 0, 1)
        },
        'popular_tests': popular_tests,
        'trend_data': trend_data
    })


@app.route('/api/test/<int:test_id>/analytics')
def get_test_analytics(test_id):
    """获取测试分析数据"""
    conn = get_db()
    if not conn:
        return jsonify({'error': '数据库连接失败'}), 500

    cursor = conn.cursor(dictionary=True)

    # 测试基本信息
    cursor.execute('SELECT * FROM psychological_tests WHERE id = %s', (test_id,))
    test = cursor.fetchone()

    if not test:
        cursor.close()
        return jsonify({'error': '测试不存在'}), 404

    # 答案分布
    cursor.execute('''
        SELECT o.option_text, COUNT(ua.id) as count,
               AVG(ua.score) as avg_score
        FROM user_answers ua
        JOIN options o ON ua.option_id = o.id
        JOIN user_tests ut ON ua.user_test_id = ut.id
        WHERE ut.test_id = %s
        GROUP BY o.id
        ORDER BY count DESC
    ''', (test_id,))
    answer_distribution = cursor.fetchall()

    # 得分分布
    cursor.execute('''
        SELECT FLOOR(total_score / 10) * 10 as score_range,
               COUNT(*) as count
        FROM user_tests
        WHERE test_id = %s AND total_score IS NOT NULL
        GROUP BY FLOOR(total_score / 10) * 10
        ORDER BY score_range
    ''', (test_id,))
    score_distribution = cursor.fetchall()

    # 完成时间分析
    cursor.execute('''
        SELECT HOUR(completed_at) as hour,
               COUNT(*) as count
        FROM user_tests
        WHERE test_id = %s AND completed_at IS NOT NULL
        GROUP BY HOUR(completed_at)
        ORDER BY hour
    ''', (test_id,))
    time_distribution = cursor.fetchall()

    cursor.close()

    return jsonify({
        'test': test,
        'answer_distribution': answer_distribution,
        'score_distribution': score_distribution,
        'time_distribution': time_distribution
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)