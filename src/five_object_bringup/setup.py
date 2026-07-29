from setuptools import find_packages, setup
p='five_object_bringup'
setup(name=p, version='0.1.0', packages=find_packages(), data_files=[('share/ament_index/resource_index/packages',['resource/'+p]),('share/'+p,['package.xml']),('share/'+p+'/launch',['launch/demo.launch.py', 'launch/fr3_fake_hardware.launch.py', 'launch/fr3_gazebo.launch.py']),('share/'+p+'/config',['config/demo_params.yaml', 'config/fr3_named_poses.yaml'])], install_requires=['setuptools'], zip_safe=True, maintainer='dev', maintainer_email='dev@example.com', license='Apache-2.0')
