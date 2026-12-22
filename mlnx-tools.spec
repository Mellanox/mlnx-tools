#
# Copyright (c) 2017 Mellanox Technologies. All rights reserved.
#
# This Software is licensed under one of the following licenses:
#
# 1) under the terms of the "Common Public License 1.0" a copy of which is
#    available from the Open Source Initiative, see
#    http://www.opensource.org/licenses/cpl.php.
#
# 2) under the terms of the "The BSD License" a copy of which is
#    available from the Open Source Initiative, see
#    http://www.opensource.org/licenses/bsd-license.php.
#
# 3) under the terms of the "GNU General Public License (GPL) Version 2" a
#    copy of which is available from the Open Source Initiative, see
#    http://www.opensource.org/licenses/gpl-license.php.
#
# Licensee has the right to choose one of the above licenses.
#
# Redistributions of source code must retain the above copyright
# notice and one of the license notices.
#
# Redistributions in binary form must reproduce both the above copyright
# notice, one of the license notices in the documentation
# and/or other materials provided with the distribution.
#
#

Summary: Mellanox userland tools and scripts
Name: mlnx-tools
Version: 27.01.12
Release: 0%{?_dist}
License: GPLv2 or BSD
Url: https://github.com/Mellanox/mlnx-tools
Group: Applications/System
Source: https://github.com/Mellanox/mlnx-tools/releases/download/v%{version}/%{name}-%{version}.tar.gz
BuildRoot: %{?build_root:%{build_root}}%{!?build_root:/var/tmp/%{name}}
Vendor: Mellanox Technologies
Buildarch: noarch
Obsoletes: mlnx-ofa_kernel < 5.4, mlnx_en-utils < 5.4
%description
Mellanox userland tools and scripts

%global python_dir %{_datadir}/%{name}/python
%if "%{rhel}" == "7"
%global PYTHON2 1
%else
%global PYTHON2 0
%endif

%prep
%setup -n %{name}-%{version}
%if %{PYTHON2}
sed -i -e '1s/python3/python/' \
	python/ib2ib_setup python/mlnx_dump_parser python/mlnx_perf \
	python/mlnx_qos python/mlnx_tune python/mlx_fs_dump python/tc_wrap.py \
	python/Python/dcbnetlink.py
%endif

%install
rm -rf %{buildroot}

add_env()
{
	efile=$1
	evar=$2
	epath=$3

cat >> $efile << EOF
if ! echo \$${evar} | grep -q $epath ; then
	export $evar=$epath:\$$evar
fi

EOF
}

touch mlnx-tools-files
export PKG_VERSION="%{version}"
%make_install SBIN_DIR=%{_sbindir}

%if 0%{?sle_version} == 150700 && !0%{?is_opensuse}
# SLES 15 SP7 installs both hugepage helpers in /sbin, separate from /usr/sbin.
if ( . /etc/os-release && [ "$ID" = sles ] ); then
    sed -i 's|/usr/sbin/doca-hugepages|/sbin/doca-hugepages|' \
        %{buildroot}/sbin/mlnx-bf-hugepages \
        %{buildroot}/sbin/mlnx_bf_configure_ovs
    sed -i 's|^ExecStart=/usr/sbin/mlnx-bf-hugepages$|ExecStart=/sbin/mlnx-bf-hugepages|' \
        %{buildroot}/usr/lib/systemd/system/mlnx-bf-hugepages-ready.service
fi
%endif

%if "%{_prefix}" != "/usr"
	conf_env=/etc/profile.d/mlnx-tools.sh
	install -d %{buildroot}/etc/profile.d
	add_env %{buildroot}$conf_env PATH %{_bindir}
	add_env %{buildroot}$conf_env PATH %{_sbindir}
	echo $conf_env >> mlnx-tools-files
%endif
install -d %{buildroot}/etc/mellanox/hugepages.d

%clean
rm -rf %{buildroot}

%if "%{_prefix}" != "/usr"
%files -f mlnx-tools-files
%else
%files
%endif
%license LICENSE
%doc doc/*
%defattr(-,root,root,-)
/sbin/sysctl_perf_tuning
/sbin/mlnx_bf_configure
/sbin/mlnx_bf_configure.env
/sbin/mlnx_bf_configure_ct
/sbin/mlnx_bf_configure_ovs
/sbin/mlnx_bf_configure_reset
/sbin/mlnx-sf
/sbin/doca-hugepages
/sbin/mlnx-bf-hugepages
%{_bindir}/mlnx_dump_parser
%{_bindir}/mlnx_perf
%{_bindir}/mlnx_qos
%{_bindir}/mlx_fs_dump
%{_bindir}/tc_wrap.py
%{_sbindir}/cma_roce_mode
%{_sbindir}/cma_roce_tos
%{_sbindir}/common_irq_affinity.sh
%{_sbindir}/compat_gid_gen
%{_sbindir}/mlnx_affinity
%{_sbindir}/mlnxofedctl
%{_sbindir}/set_irq_affinity_bynode.sh
%{_sbindir}/set_irq_affinity_cpulist.sh
%{_sbindir}/set_irq_affinity.sh
%{_sbindir}/show_counters
%{_sbindir}/show_gids
%{_sbindir}/show_irq_affinity_hints.sh
%{_sbindir}/show_irq_affinity.sh
%{_sbindir}/ib2ib_setup
%{_sbindir}/mlnx_tune
%{_mandir}/man8/*.8*
%{python_dir}/dcbnetlink.py*
%{python_dir}/netlink.py*
/lib/udev/mlnx_bf_udev
/etc/mellanox/hugepages.d
/usr/lib/systemd/system/mlnx-bf-hugepages-ready.service
/usr/lib/systemd/system/mlnx_bf_configure_ovs.service
/usr/lib/systemd/system/mlnx_bf_configure_reset.service
/usr/lib/systemd/system/openvswitch.service.d/hugepages.conf
/usr/lib/systemd/system/ovs-vswitchd.service.d/hugepages.conf

%post
if [ $1 -ge 1 ]; then
	systemctl daemon-reload >/dev/null 2>&1 || :
	systemctl enable mlnx_bf_configure_ovs.service >/dev/null 2>&1 || :
	systemctl enable mlnx_bf_configure_reset.service >/dev/null 2>&1 || :
fi

%preun
if [ $1 -eq 0 ]; then
	systemctl disable mlnx_bf_configure_ovs.service >/dev/null 2>&1 || :
	systemctl disable mlnx_bf_configure_reset.service >/dev/null 2>&1 || :
fi

%changelog
* Wed May 12 2021 Tzafrir Cohen <nvidia@cohens.org.il> - 5.2.0-1
- MLNX_OFED branch
* Wed Nov  1 2017 Vladimir Sokolovsky <vlad@mellanox.com> - 4.6.0-1
- Initial packaging
