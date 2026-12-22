import { useCallback, useEffect, useState } from 'react';
import { errorMessage } from '../../services/auth';
import { fetchProfile, fetchRoles, fetchSkills } from './api';
import type { Profile, Role, Skill } from './api';

export function useProfileData(includeSkills = true) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [roles, setRoles] = useState<Role[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [loading, setLoading] = useState(true);
  const [loaded, setLoaded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const reload = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [current, roleList, skillList] = await Promise.all([
        fetchProfile(),
        fetchRoles(),
        includeSkills ? fetchSkills() : Promise.resolve([]),
      ]);
      setProfile(current);
      setRoles(roleList);
      setSkills(skillList);
      setLoaded(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [includeSkills]);

  useEffect(() => {
    let mounted = true;
    queueMicrotask(() => {
      if (mounted) void reload();
    });
    return () => {
      mounted = false;
    };
  }, [reload]);

  async function mutate(operation: () => Promise<unknown>): Promise<boolean> {
    setBusy(true);
    setError('');
    try {
      await operation();
      setProfile(await fetchProfile());
      return true;
    } catch (err) {
      setError(errorMessage(err));
      return false;
    } finally {
      setBusy(false);
    }
  }

  return { profile, roles, skills, loading, loaded, busy, error, reload, mutate };
}

export type ProfileData = ReturnType<typeof useProfileData>;
