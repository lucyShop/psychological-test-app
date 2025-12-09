import mysql.connector


def create_database():
    """创建数据库和表"""
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='123456'  # 改为您的密码
    )

    cursor = conn.cursor()

    # 创建数据库
    cursor.execute("CREATE DATABASE IF NOT EXISTS psychological_tests")
    cursor.execute("USE psychological_tests")

    # 创建简单的表结构
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS psychological_tests (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            description TEXT,
            category_id INT,
            questions_count INT DEFAULT 5,
            estimated_time INT DEFAULT 5,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS test_categories (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL
        )
    """)

    # 插入示例数据
    cursor.execute("INSERT IGNORE INTO test_categories (name) VALUES ('性格测试')")
    cursor.execute("INSERT IGNORE INTO test_categories (name) VALUES ('情绪评估')")

    cursor.execute("""
        INSERT INTO psychological_tests 
        (title, description, category_id, questions_count, estimated_time) 
        VALUES 
        ('MBTI性格测试', '了解您的性格类型', 1, 5, 5),
        ('情绪状态评估', '评估当前情绪状态', 2, 5, 5)
    """)

    conn.commit()

    # 验证数据
    cursor.execute("SELECT * FROM psychological_tests")
    tests = cursor.fetchall()

    print(f"✅ 已创建 {len(tests)} 个测试:")
    for test in tests:
        print(f"   - ID: {test[0]}, 标题: {test[1]}")

    cursor.close()
    conn.close()

    print("\n✅ 数据库初始化完成！")


if __name__ == "__main__":
    create_database()