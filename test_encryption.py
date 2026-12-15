from encryption import (
    encrypt_report,
    decrypt_report,
)


def main() -> None:

    test_report = {
        "child": "test",
        "accuracy": 90,
        "struggles": 2,
        "message": "This is a private report.",
    }

    encrypted_file = encrypt_report(
        test_report,
        "reports/encrypted/test_report.enc",
    )

    print(
        f"Encrypted report created: {encrypted_file}"
    )

    recovered_report = decrypt_report(
        encrypted_file
    )

    print()
    print("Decrypted report:")
    print(recovered_report)


if __name__ == "__main__":
    main()