from environment import (
    EnvironmentInfo,
    get_environment_info,
    is_supported_environment,
)


def test_get_environment_info():
    info = get_environment_info()

    assert isinstance(info, EnvironmentInfo)
    assert info.operating_system
    assert info.python_version
    assert info.platform_name


def test_environment_info_to_dict():
    info = get_environment_info()
    data = info.to_dict()

    assert isinstance(data, dict)
    assert "operating_system" in data
    assert "python_version" in data
    assert "platform_name" in data


def test_supported_environment():
    assert isinstance(is_supported_environment(), bool)