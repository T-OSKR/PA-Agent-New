/**
 * GitHub Contents API wrapper.
 *
 * All reads/writes go through the GitHub REST API so the web app
 * can read and update the repo's JSON files without a persistent server.
 *
 * The sha returned by readJsonFile must be passed back to writeJsonFile
 * to prevent lost-update races (GitHub API requirement).
 */

import { Octokit } from "@octokit/rest";

const octokit = new Octokit({ auth: process.env.GITHUB_TOKEN });

const [owner, repo] = (process.env.GITHUB_REPO ?? "").split("/");

export interface FileContent<T = unknown> {
  data: T;
  sha: string;
}

/** Read a JSON file from the repo. Returns parsed data + blob SHA. */
export async function readJsonFile<T = unknown>(path: string): Promise<FileContent<T>> {
  const response = await octokit.repos.getContent({ owner, repo, path });
  const file = response.data as { content: string; sha: string };
  const decoded = Buffer.from(file.content, "base64").toString("utf-8");
  return { data: JSON.parse(decoded) as T, sha: file.sha };
}

/** Write a JSON file back to the repo. sha must come from the prior readJsonFile call. */
export async function writeJsonFile(
  path: string,
  data: unknown,
  sha: string,
  message: string,
): Promise<void> {
  const content = Buffer.from(JSON.stringify(data, null, 2) + "\n").toString("base64");
  await octokit.repos.createOrUpdateFileContents({
    owner,
    repo,
    path,
    message,
    content,
    sha,
  });
}

/** Read a JSON file, apply a transform, write it back atomically. */
export async function updateJsonFile<T>(
  path: string,
  transform: (data: T) => T,
  message: string,
): Promise<void> {
  const { data, sha } = await readJsonFile<T>(path);
  const updated = transform(data);
  await writeJsonFile(path, updated, sha, message);
}

/** Read multiple JSON files in parallel. */
export async function readManyJsonFiles<T>(paths: string[]): Promise<T[]> {
  const results = await Promise.all(paths.map((p) => readJsonFile<T>(p)));
  return results.map((r) => r.data);
}
